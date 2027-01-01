// SPDX-License-Identifier: GPL-2.0
/*
 * Holds a monitor's memory and descriptors after every process of it is dead,
 * and then makes a process in them.
 *
 * KVM answers the memory (the mm) that made a machine, and no process can join
 * the mm of a dead one. But a kernel thread can take on any mm that is held,
 * and what it clones with CLONE_VM shares it. user_mode_thread() makes such a
 * child that goes on in user space: it is how the kernel makes init. The child
 * begins where the monitor said, in the monitor's own code, as its new keeper.
 */
#include <linux/cred.h>
#include <linux/fdtable.h>
#include <linux/fs.h>
#include <linux/kprobes.h>
#include <linux/kthread.h>
#include <linux/list.h>
#include <linux/miscdevice.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/pid.h>
#include <linux/sched/mm.h>
#include <linux/sched/signal.h>
#include <linux/sched/task.h>
#include <linux/sched/task_stack.h>
#include <linux/slab.h>
#include <linux/uaccess.h>
#include <linux/wait.h>
#include <linux/workqueue.h>
#include <asm/processor.h>

#include "ninelives.h"

/* A memory in which so many keepers were made, one after the other, is let go of. */
#define KEEPERS 8

struct kept {
	struct list_head list;
	u64 id;
	struct mm_struct *mm;
	struct files_struct *files;
	const struct cred *cred;
	u64 entry, stack;
	struct pid *monitor, *lender, *keeper;
	struct wait_queue_entry monitor_ends, lender_ends, keeper_ends;
	/* When the first thread of the monitor that is known to have ended did. */
	u64 ended;
	struct delayed_work look;
	unsigned int made;
	bool over;
};

static LIST_HEAD(all);
static DEFINE_MUTEX(lock);
static u64 last;
static struct workqueue_struct *queue;
static pid_t (*make_user)(int (*fn)(void *), void *arg, unsigned long flags);

static bool dead(struct pid *pid)
{
	struct task_struct *task;
	bool gone;

	rcu_read_lock();
	task = pid_task(pid, PIDTYPE_TGID);
	gone = !task || (task->exit_state && thread_group_empty(task));
	rcu_read_unlock();
	return gone;
}

static int ends(struct wait_queue_entry *wait, unsigned int mode, int sync, void *key)
{
	struct kept *kept = wait->private;

	if (wait != &kept->keeper_ends)
		cmpxchg64(&kept->ended, 0, ktime_get_ns());
	mod_delayed_work(queue, &kept->look, 0);
	return 0;
}

static void watch(struct kept *kept, struct pid *pid, struct wait_queue_entry *wait)
{
	init_waitqueue_func_entry(wait, ends);
	wait->private = kept;
	add_wait_queue(&pid->wait_pidfd, wait);
}

static void unwatch(struct pid *pid, struct wait_queue_entry *wait)
{
	remove_wait_queue(&pid->wait_pidfd, wait);
	put_pid(pid);
}

static struct files_struct *wear(struct files_struct *files)
{
	struct files_struct *before;

	task_lock(current);
	before = current->files;
	current->files = files;
	task_unlock(current);
	return before;
}

/* The first and only thing the new process does in the kernel. */
static int born(void *arg)
{
	struct kept *kept = arg;

	/* A kernel thread's own are full: the new process has the monitor's. */
	commit_creds((struct cred *)get_cred(kept->cred));
	/* A child of a kernel thread ignores every signal; the code it goes on in
	 * waits for children of its own. */
	spin_lock_irq(&current->sighand->siglock);
	for (int i = 0; i < _NSIG; i++)
		current->sighand->action[i].sa.sa_handler = SIG_DFL;
	spin_unlock_irq(&current->sighand->siglock);
	start_thread(current_pt_regs(), kept->entry, kept->stack);
	return 0;
}

struct making {
	struct kept *kept;
	pid_t pid;
	struct completion done;
};

static int make(void *arg)
{
	struct making *making = arg;
	struct kept *kept = making->kept;
	struct files_struct *own;

	kthread_use_mm(kept->mm);
	own = wear(kept->files);
	making->pid = make_user(born, kept, CLONE_FILES | SIGCHLD);
	wear(own);
	kthread_unuse_mm(kept->mm);
	kthread_complete_and_exit(&making->done, 0);
}

/* Ends, and the descriptors with it, which nobody else may have. The module is
 * not to be unloaded before the last instruction of this is run. */
static int bury(void *files)
{
	struct files_struct *own = wear(files);

	atomic_dec(&own->count); /* init's, which never ends */
	module_put_and_kthread_exit(0);
}

/* Under the lock. What is freed here may sleep. */
static void drop(struct kept *kept)
{
	list_del(&kept->list);
	kept->over = true;
	unwatch(kept->monitor, &kept->monitor_ends);
	unwatch(kept->lender, &kept->lender_ends);
	if (kept->keeper)
		unwatch(kept->keeper, &kept->keeper_ends);
	if (current->files == kept->files) {
		atomic_dec(&kept->files->count);
	} else {
		struct task_struct *task;

		__module_get(THIS_MODULE);
		task = kthread_run(bury, kept->files, "ninelives-bury");
		if (WARN_ON(IS_ERR(task)))
			module_put(THIS_MODULE);
	}
	mmput(kept->mm);
	put_cred(kept->cred);
	/* Nobody can queue it any more but itself. */
	cancel_delayed_work(&kept->look);
}

static void look(struct work_struct *work)
{
	struct kept *kept = container_of(to_delayed_work(work), struct kept, look);
	struct making making = { .kept = kept };
	struct task_struct *task;

	mutex_lock(&lock);
	if (kept->over || !dead(kept->monitor))
		goto out;
	if (kept->keeper && !dead(kept->keeper))
		goto out;
	if (kept->made++ == KEEPERS) {
		pr_warn("ninelives: %llu: %d keepers died in it, it is let go of\n", kept->id, KEEPERS);
		drop(kept);
		mutex_unlock(&lock);
		kfree(kept);
		module_put(THIS_MODULE);
		return;
	}
	init_completion(&making.done);
	task = kthread_run(make, &making, "ninelives-make");
	if (IS_ERR(task))
		goto again;
	wait_for_completion(&making.done);
	if (making.pid < 0)
		goto again;
	if (kept->keeper)
		unwatch(kept->keeper, &kept->keeper_ends);
	kept->keeper = find_get_pid(making.pid);
	if (!kept->keeper)
		goto again;
	watch(kept, kept->keeper, &kept->keeper_ends);
	pr_info("ninelives: %llu: every process of it is dead; %d goes on in its memory\n", kept->id, making.pid);
	/* It may have died before it was watched. */
	if (dead(kept->keeper))
		goto again;
	goto out;
again:
	queue_delayed_work(queue, &kept->look, msecs_to_jiffies(10));
out:
	mutex_unlock(&lock);
}

static long hold(struct kept_hold __user *at)
{
	struct kept_hold said;
	struct kept *kept;

	if (copy_from_user(&said, at, sizeof(said)))
		return -EFAULT;
	if (said.entry >= TASK_SIZE_MAX || said.stack >= TASK_SIZE_MAX)
		return -EINVAL;
	kept = kzalloc(sizeof(*kept), GFP_KERNEL);
	if (!kept)
		return -ENOMEM;
	kept->entry = said.entry;
	kept->stack = said.stack;
	INIT_DELAYED_WORK(&kept->look, look);
	mutex_lock(&lock);
	said.id = kept->id = ++last;
	if (copy_to_user(at, &said, sizeof(said))) {
		mutex_unlock(&lock);
		kfree(kept);
		return -EFAULT;
	}
	kept->mm = current->mm;
	mmget(kept->mm);
	kept->files = current->files;
	atomic_inc(&kept->files->count);
	kept->cred = get_current_cred();
	kept->monitor = get_task_pid(current, PIDTYPE_TGID);
	kept->lender = get_task_pid(current, PIDTYPE_PID);
	watch(kept, kept->monitor, &kept->monitor_ends);
	watch(kept, kept->lender, &kept->lender_ends);
	list_add(&kept->list, &all);
	__module_get(THIS_MODULE);
	mutex_unlock(&lock);
	return 0;
}

static long of_held(unsigned int order, u64 id, u64 *ended)
{
	struct kept *kept;
	struct pid *pid;
	long result = -ENOENT;

	mutex_lock(&lock);
	list_for_each_entry(kept, &all, list)
		if (kept->id == id && kept->mm == current->mm)
			goto found;
	mutex_unlock(&lock);
	return result;
found:
	pid = get_task_pid(current, PIDTYPE_TGID);
	if (order == KEPT_DROP) {
		drop(kept);
		mutex_unlock(&lock);
		put_pid(pid);
		cancel_delayed_work_sync(&kept->look);
		kfree(kept);
		module_put(THIS_MODULE);
		return 0;
	}
	result = 0;
	*ended = READ_ONCE(kept->ended);
	if (kept->keeper == pid) {
		put_pid(pid);
	} else if (kept->keeper && !dead(kept->keeper)) {
		put_pid(pid);
		result = -ESTALE;
	} else {
		if (kept->keeper)
			unwatch(kept->keeper, &kept->keeper_ends);
		kept->keeper = pid;
		watch(kept, pid, &kept->keeper_ends);
	}
	mutex_unlock(&lock);
	return result;
}

static long ordered(struct file *file, unsigned int order, unsigned long at)
{
	u64 id, ended = 0;
	long result;

	if (!current->mm)
		return -EINVAL;
	if (order == KEPT_HOLD)
		return hold((void __user *)at);
	if (order != KEPT_KEEPER && order != KEPT_DROP)
		return -ENOTTY;
	if (copy_from_user(&id, (void __user *)at, sizeof(id)))
		return -EFAULT;
	result = of_held(order, id, &ended);
	/* After a drop the file may be all that is left of it, and it is the caller's. */
	if (!result && order == KEPT_KEEPER && copy_to_user((void __user *)at, &ended, sizeof(ended)))
		return -EFAULT;
	return result;
}

static const struct file_operations operations = {
	.owner = THIS_MODULE,
	.unlocked_ioctl = ordered,
};

static struct miscdevice device = {
	.minor = MISC_DYNAMIC_MINOR,
	.name = "ninelives",
	.fops = &operations,
	.mode = 0600,
};

static int __init begin(void)
{
	/* The one function used here that the kernel does not export. */
	struct kprobe probe = { .symbol_name = "user_mode_thread" };
	int error = register_kprobe(&probe);

	if (error < 0)
		return error;
	make_user = (void *)probe.addr;
	unregister_kprobe(&probe);
	queue = alloc_workqueue("ninelives", WQ_UNBOUND | WQ_HIGHPRI | WQ_MEM_RECLAIM, 0);
	if (!queue)
		return -ENOMEM;
	error = misc_register(&device);
	if (error)
		destroy_workqueue(queue);
	return error;
}

static void __exit end(void)
{
	misc_deregister(&device);
	destroy_workqueue(queue);
}

module_init(begin);
module_exit(end);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Holds a machine's monitor after all of its processes are dead");
