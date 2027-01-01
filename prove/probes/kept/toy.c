/* A machine of one processor that counts, its monitor, and its keeper.
 * toy count PATH   runs it; who is there and what was read goes to PATH. */
#define _GNU_SOURCE
#include <fcntl.h>
#include <linux/kvm.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <asm/prctl.h>
#include <poll.h>
#include <pthread.h>
#include <unistd.h>
#include "../../../kernel/ninelives.h"

static int vm, cpu, out, monitor, dev;
static __u64 id, *ram;
static struct kvm_run *run;
static char stack[1 << 16] __attribute__((aligned(64)));
__attribute__((used)) unsigned long tls;
static volatile int generation;

#define MUST(x) ({ long r_ = (long)(x); if (r_ < 0) { perror(#x); _exit(1); } r_; })

static void say(const char *who)
{
	struct kvm_regs regs = {};
	char line[256];
	int got = ioctl(cpu, KVM_GET_REGS, &regs);
	int n = snprintf(line, sizeof line, "%s pid %d get_regs %d counter %llu memory %llu rip %llx pattern %llx\n",
			 who, getpid(), got, regs.rbx, ram[512], regs.rip, regs.r12);
	write(out, line, n);
}

/* Counts in a register and in memory, for good. */
static const unsigned char guest[] = {
	0x48, 0xff, 0xc3,				/* inc rbx */
	0x48, 0x89, 0x1c, 0x25, 0x00, 0x10, 0x00, 0x00,	/* mov [0x1000], rbx */
	0xeb, 0xf3,					/* jmp back */
};

static int keep(void *none)
{
	int error;

	(void)none;
	prctl(PR_SET_NAME, "toy-keeper");
	__u64 both = id;
	error = ioctl(dev, KEPT_KEEPER, &both);
	if (error) { write(out, "keeper refused\n", 15); _exit(3); }
	struct pollfd polled = { .fd = monitor, .events = POLLIN };
	poll(&polled, 1, -1);
	generation++;
	say(generation == 1 ? "keeper" : "another");
	/* The machine itself goes on in this process for a while. */
	signal(SIGALRM, SIG_DFL);
	struct timespec begun, now;
	clock_gettime(CLOCK_MONOTONIC, &begun);
	do {
		run->immediate_exit = 0;
		struct itimerspec soon = { .it_value.tv_nsec = 50000000 };
		timer_t timer;
		struct sigevent event = { .sigev_notify = SIGEV_SIGNAL, .sigev_signo = SIGUSR1 };
		syscall(SYS_timer_create, CLOCK_MONOTONIC, &event, &timer);
		syscall(SYS_timer_settime, timer, 0, &soon, 0);
		ioctl(cpu, KVM_RUN, 0);
		syscall(SYS_timer_delete, timer);
		clock_gettime(CLOCK_MONOTONIC, &now);
	} while (now.tv_sec - begun.tv_sec < 2);
	say("ran on");
	ioctl(dev, KEPT_DROP, &id);
	_exit(0);
}

static void nothing(int signal) { (void)signal; }

/* Where the module has a process begin: nothing is set but the stack, so the
 * thread-local storage comes first: arch_prctl(ARCH_SET_FS, tls). */
__attribute__((used, noreturn)) static void begun(void)
{
	struct sigaction action = { .sa_handler = nothing };
	sigaction(SIGUSR1, &action, 0);
	keep(0);
	_exit(0);
}
__asm__(".globl entry\nentry:\n xor %ebp,%ebp\n and $-16,%rsp\n"
	" mov $158,%eax\n mov $0x1002,%edi\n mov tls(%rip),%rsi\n syscall\n call begun\n");
extern char entry[];

static void *lend(void *none)
{
	sigset_t set;
	sigfillset(&set);
	sigdelset(&set, SIGUSR1);
	pthread_sigmask(SIG_SETMASK, &set, 0);
	syscall(SYS_arch_prctl, ARCH_GET_FS, &tls);
	for (;;) {
		int keeper = clone(keep, stack + sizeof stack, CLONE_VM | CLONE_FILES, 0);
		char line[64];
		write(out, line, snprintf(line, sizeof line, "pids %d %d\n", getpid(), keeper));
		waitpid(keeper, 0, __WALL);
	}
	return none;
}

int main(int count, char **words)
{
	struct kvm_sregs sregs;
	pthread_t lender;

	(void)count;
	out = MUST(open(words[1], O_WRONLY | O_CREAT | O_TRUNC | O_APPEND, 0644));
	dev = MUST(open("/dev/ninelives", O_RDWR | O_CLOEXEC));
	int kvm = MUST(open("/dev/kvm", O_RDWR | O_CLOEXEC));
	vm = MUST(ioctl(kvm, KVM_CREATE_VM, 0));
	ram = mmap(0, 1 << 20, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
	struct kvm_userspace_memory_region region = { .memory_size = 1 << 20, .userspace_addr = (__u64)ram };
	MUST(ioctl(vm, KVM_SET_USER_MEMORY_REGION, &region));
	memcpy(ram, guest, sizeof guest);
	/* Long mode, with one page of 1 GiB. */
	ram[0x2000 / 8] = 0x3000 | 3;
	ram[0x3000 / 8] = 0x83;
	cpu = MUST(ioctl(vm, KVM_CREATE_VCPU, 0));
	{
		struct kvm_cpuid2 *cpuid = calloc(1, sizeof *cpuid + 100 * sizeof cpuid->entries[0]);
		cpuid->nent = 100;
		MUST(ioctl(kvm, KVM_GET_SUPPORTED_CPUID, cpuid));
		MUST(ioctl(cpu, KVM_SET_CPUID2, cpuid));
	}
	run = mmap(0, MUST(ioctl(kvm, KVM_GET_VCPU_MMAP_SIZE, 0)), PROT_READ | PROT_WRITE, MAP_SHARED, cpu, 0);
	MUST(ioctl(cpu, KVM_GET_SREGS, &sregs));
	sregs.cr3 = 0x2000; sregs.cr4 = 1 << 5; sregs.cr0 = 0x80000011; sregs.efer = 0x500;
	struct kvm_segment code = { .limit = ~0u, .selector = 8, .type = 11, .present = 1, .s = 1, .l = 1, .g = 1 };
	struct kvm_segment data = { .limit = ~0u, .selector = 16, .type = 3, .present = 1, .s = 1, .db = 1, .g = 1 };
	sregs.cs = code;
	sregs.ds = sregs.es = sregs.fs = sregs.gs = sregs.ss = data;
	MUST(ioctl(cpu, KVM_SET_SREGS, &sregs));
	struct kvm_regs regs = { .rflags = 2, .r12 = 0x91e5 };
	MUST(ioctl(cpu, KVM_SET_REGS, &regs));
	monitor = MUST(syscall(SYS_pidfd_open, getpid(), 0));
	struct kept_hold said = { .entry = (__u64)entry, .stack = (__u64)(stack + sizeof stack) };
	MUST(ioctl(dev, KEPT_HOLD, &said));
	id = said.id;
	pthread_create(&lender, 0, lend, 0);
	for (;;)
		ioctl(cpu, KVM_RUN, 0);
}
