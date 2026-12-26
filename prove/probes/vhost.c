/* Does a vhost-net queue go on after the process that owns it was killed?
 * A process that shares its address space and descriptors puts frames in the same queue.
 * The queue's kernel thread is made in one of two ways (Linux 6.17 and later):
 * as a task of the owner (the default) or as a thread of the kernel.
 * cc -O2 -o vhost vhost.c && unshare -Urn ./vhost task; unshare -Urn ./vhost kthread */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/if.h>
#include <linux/if_tun.h>
#include <linux/vhost.h>
#include <linux/virtio_ring.h>
#include <sched.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>
#define N 256
#define DO(x) do{ if((x)<0){ perror(#x); _exit(9);} }while(0)
static char stack[65536]; static unsigned char *mem; static struct vring ring; static int fd,kick,call; static volatile int owned; static int kthread;
static int owner(void*x){
  DO(fd=open("/dev/vhost-net",O_RDWR));
  if(kthread){ __u8 k=VHOST_FORK_OWNER_KTHREAD; DO(ioctl(fd,VHOST_SET_FORK_FROM_OWNER,&k)); }
  DO(ioctl(fd,VHOST_SET_OWNER));
  __u64 f=(1ULL<<32)|(1ULL<<VHOST_NET_F_VIRTIO_NET_HDR); DO(ioctl(fd,VHOST_SET_FEATURES,&f));
  struct { struct vhost_memory m; struct vhost_memory_region r; } t={{1,0},{(unsigned long)mem,1<<20,(unsigned long)mem,0}}; DO(ioctl(fd,VHOST_SET_MEM_TABLE,&t));
  int tap; DO(tap=open("/dev/net/tun",O_RDWR|O_NONBLOCK)); struct ifreq i={.ifr_flags=IFF_TAP|IFF_NO_PI}; strcpy(i.ifr_name,"t0"); DO(ioctl(tap,TUNSETIFF,&i));
  int s; DO(s=socket(AF_INET,SOCK_DGRAM,0)); i.ifr_flags=IFF_UP; DO(ioctl(s,SIOCSIFFLAGS,&i));
  kick=eventfd(0,0); call=eventfd(0,EFD_NONBLOCK);
  struct vhost_vring_state n={1,N}, b={1,0}; DO(ioctl(fd,VHOST_SET_VRING_NUM,&n)); DO(ioctl(fd,VHOST_SET_VRING_BASE,&b));
  struct vhost_vring_addr a={.index=1,.desc_user_addr=(unsigned long)ring.desc,.avail_user_addr=(unsigned long)ring.avail,.used_user_addr=(unsigned long)ring.used}; DO(ioctl(fd,VHOST_SET_VRING_ADDR,&a));
  struct vhost_vring_file k={1,kick}, c={1,call}, d={1,tap}; DO(ioctl(fd,VHOST_SET_VRING_KICK,&k)); DO(ioctl(fd,VHOST_SET_VRING_CALL,&c)); DO(ioctl(fd,VHOST_NET_SET_BACKEND,&d));
  owned=1; for(;;) pause();
}
static int send_frames(int count){            /* puts frames in the queue; how many were taken within a second */
  unsigned short from=ring.used->idx;
  for(int k=0;k<count;k++){ unsigned short at=ring.avail->idx, id=at%N; unsigned char *p=mem+0x10000+id*128; memset(p,0,128); memset(p+12,0xff,6); p[24]=0x88; p[25]=0xb5;
    ring.desc[id]=(struct vring_desc){(unsigned long)p,12+60,0,0}; ring.avail->ring[id]=id; __sync_synchronize(); ring.avail->idx=at+1; __u64 one=1; if(write(kick,&one,8)!=8) return -1;
    for(int w=0;w<1000&&(unsigned short)(*(volatile unsigned short*)&ring.used->idx-from)<=k;w++) usleep(1000); }
  return (unsigned short)(ring.used->idx-from);
}
int main(int n,char**a){
  kthread=n>1&&!strcmp(a[1],"kthread"); mem=mmap(0,1<<20,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0); vring_init(&ring,N,mem,4096);
  int st,pid=clone(owner,stack+sizeof stack,CLONE_VM|CLONE_FILES|SIGCHLD,0);
  while(!owned){ if(waitpid(pid,&st,WNOHANG)==pid) return 2; usleep(100); }
  int before=send_frames(100); kill(pid,SIGKILL); waitpid(pid,&st,0); int after=send_frames(5);
  if(after==5) after+=send_frames(95);
  printf("%s: frames taken before the kill %d of 100, after the kill of the owner %d of 100\n",kthread?"thread of the kernel":"task of the owner",before,after);
  return after!=100; }
