/* Can a KVM machine outlive the SIGKILL of any process that holds it?
 *
 * Two holders share one address space and one table of descriptors, but not signals
 * (CLONE_VM|CLONE_FILES, no CLONE_THREAD). One runs the processor, the other watches it.
 * Whichever is killed, the other makes a new one by itself. The killer is a process that
 * shares neither their memory nor their descriptors; it picks one of the two at random.
 *
 * Covers one processor and port writes; no devices, no interrupts, no virtax.
 * cc -O2 -o kill9 kill9.c && ./kill9 [kills] */
#define _GNU_SOURCE
#include <fcntl.h>
#include <linux/kvm.h>
#include <poll.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

/* The holders share one errno, so they use none: calls return -errno. */
static long sys(long n,long a,long b,long c,long d){
  register long r10 __asm__("r10")=d; long r;
  __asm__ volatile("syscall":"=a"(r):"a"(n),"D"(a),"S"(b),"d"(c),"r"(r10):"rcx","r11","memory"); return r;
}
#define HANDLED 0xffff
struct told { volatile int pid[2], runs; volatile unsigned long exits, half, twice, missing, failed; volatile unsigned last; };
static struct told *told;              /* shared with the killer, for counting only */
static int vcpu; static struct kvm_run *run; static unsigned char *mem;
static char stacks[2][65536] __attribute__((aligned(64)));

static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec/1e6;}
static void fail(int why){ told->failed=why; sys(SYS_exit,why,0,0,0); }

/* The request stands in the page that KVM shares with user space and outlives a killed holder.
 * It is marked once served; one without the mark is served by whoever comes next. */
static void serve(void){
  unsigned v; memcpy(&v,(char*)run+run->io.data_offset,4);
  if(v==told->last) told->twice++; else { if(v!=told->last+1) told->missing++; told->last=v; }
  told->exits++; __atomic_store_n(&run->exit_reason,HANDLED,__ATOMIC_SEQ_CST);
}
static int holder(void *slot);
static int watch(int me){                /* a descriptor that says when the other one is dead */
  int fd=sys(SYS_pidfd_open,told->pid[!me],0,0,0); return fd;
}
static int dead(int fd,int wait){ struct pollfd p={.fd=fd,.events=POLLIN}; if(fd<0) return 1; return sys(SYS_poll,(long)&p,1,wait,0)>0; }
static int another(int me){              /* makes the other holder again and watches it */
  int pid=clone(holder,stacks[!me]+65536,CLONE_VM|CLONE_FILES|CLONE_PARENT|SIGCHLD,(void*)(long)!me);
  if(pid<0) fail(7);
  told->pid[!me]=pid; return watch(me);
}
static int holder(void *slot){                          /* never returns */
  int me=(int)(long)slot, other=-1;
  told->pid[me]=sys(SYS_getpid,0,0,0,0);
  if(!told->pid[!me]){ other=another(me); }           /* the very first */
  else other=watch(me);
  while(told->runs!=me){                                /* stand by */
    if(dead(other,-1)){ sys(SYS_close,other,0,0,0); told->runs=me; }
  }
  if(other<0||dead(other,0)) other=another(me);
  if(run->exit_reason==KVM_EXIT_IO){ told->half++; serve(); }
  for(unsigned n=0;;n++){
    long r=sys(SYS_ioctl,vcpu,KVM_RUN,0,0);
    if(r==-4) continue;
    if(r<0) fail(3);
    if(run->exit_reason!=KVM_EXIT_IO) fail(4);
    serve();
    if(n%16==0 && dead(other,0)){ sys(SYS_close,other,0,0,0); other=another(me); }
  }
}
static void machine(void){
  mem=mmap(0,0x2000,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
  /* 16-bit: mov dx,0x10; l: inc dword [0x2000]; mov eax,[0x2000]; out dx,eax; jmp l */
  unsigned char code[]={0xba,0x10,0x00, 0x66,0xff,0x06,0x00,0x20, 0x66,0xa1,0x00,0x20, 0x66,0xef, 0xeb,0xf3};
  memcpy(mem,code,sizeof code);
  int kvm=open("/dev/kvm",O_RDWR), vm=ioctl(kvm,KVM_CREATE_VM,0); if(vm<0) fail(5);
  struct kvm_userspace_memory_region r={.guest_phys_addr=0x1000,.memory_size=0x2000,.userspace_addr=(unsigned long)mem};
  if(ioctl(vm,KVM_SET_USER_MEMORY_REGION,&r)<0) fail(6);
  vcpu=ioctl(vm,KVM_CREATE_VCPU,0);
  run=mmap(0,ioctl(kvm,KVM_GET_VCPU_MMAP_SIZE,0),PROT_READ|PROT_WRITE,MAP_SHARED,vcpu,0);
  struct kvm_sregs s; ioctl(vcpu,KVM_GET_SREGS,&s); s.cs.base=s.ds.base=0; s.cs.selector=s.ds.selector=0; ioctl(vcpu,KVM_SET_SREGS,&s);
  struct kvm_regs g={.rip=0x1000,.rflags=2}; ioctl(vcpu,KVM_SET_REGS,&g);
}
int main(int n,char **a){
  int kills=n>1?atoi(a[1]):1000, ran=0; double worst=0;
  told=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
  if(!fork()){ machine(); holder((void*)0); }
  srand(getpid());
  while(told->exits<1000||!told->pid[1]){ if(told->failed){printf("failed: %lu\n",told->failed);return 1;} usleep(100); }
  for(int i=1;i<=kills;i++){
    usleep(1000+rand()%2000);
    int which=rand()&1, pid=told->pid[which], other=told->pid[!which], runs=told->runs==which;
    double t=now(); kill(pid,SIGKILL); int st; if(waitpid(pid,&st,__WALL)!=pid||!WIFSIGNALED(st)){printf("kill %d: it had ended by itself\n",i);return 1;}
    unsigned long before=told->exits; ran+=runs;
    while(told->exits==before||told->pid[which]==pid){
      if(told->failed||now()-t>2000||kill(other,0)){printf("kill %d: the machine is gone (%lu)\n",i,told->failed);return 1;}
    }
    double d=now()-t; if(d>worst) worst=d;
  }
  printf("%d kills, %d of them of the holder that ran the processor; requests %lu, found half done %lu, served twice %lu, missing %lu; "
         "longest until the machine ran and had two holders again %.2f ms\n",kills,ran,told->exits,told->half,told->twice,told->missing,worst);
  kill(told->pid[0],SIGKILL); kill(told->pid[1],SIGKILL); while(waitpid(-1,0,__WALL)>0);
  return told->missing!=0;
}
