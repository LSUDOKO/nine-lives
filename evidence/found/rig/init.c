#define _GNU_SOURCE
#include <fcntl.h>
#include <net/if.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/reboot.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
#include <linux/ethtool.h>
#include <linux/sockios.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
static int load(const char*p){int f=open(p,O_RDONLY);int r=syscall(SYS_finit_module,f,"",0);printf("guest: insmod %s: %s\n",p,r?strerror(errno):"ok");close(f);return r;}
static int channels(int s,const char*n,struct ethtool_channels*c){struct ifreq r;memset(&r,0,sizeof r);strcpy(r.ifr_name,n);r.ifr_data=(void*)c;return ioctl(s,SIOCETHTOOL,&r);}
static void timed(const char*what,int want,int s,const char*n){
  printf("guest: %s ...\n",what);double t=now();pid_t p=fork();
  if(!p){ if(want){struct ethtool_channels c={.cmd=ETHTOOL_GCHANNELS};channels(s,n,&c);c.cmd=ETHTOOL_SCHANNELS;c.combined_count=want;_exit(channels(s,n,&c)?errno:0);}
    struct ifreq r;memset(&r,0,sizeof r);strcpy(r.ifr_name,n);r.ifr_flags=IFF_UP;_exit(ioctl(s,SIOCSIFFLAGS,&r)?errno:0);}
  int st; for(;;){ if(waitpid(p,&st,WNOHANG)==p){printf("guest: %s: %s after %.3f s\n",what,WEXITSTATUS(st)?strerror(WEXITSTATUS(st)):"done",now()-t);return;}
    if(now()-t>10){char b[64],l[512];snprintf(b,64,"/proc/%d/stat",p);FILE*f=fopen(b,"r");if(f){fgets(l,512,f);fclose(f);char st=0;long u,k;sscanf(strrchr(l,')')+2,"%c %*d %*d %*d %*d %*d %*u %*u %*u %*u %*u %ld %ld",&st,&u,&k);printf("guest: %s: STILL NOT DONE after 10 s (state %c, %ld ms of kernel cpu time)\n",what,st,k*10);}return;}
    usleep(10000);} }
int main(void){setvbuf(stdout,0,_IONBF,0);mkdir("/proc",0755);mkdir("/sys",0755);mount("p","/proc","proc",0,0);mount("s","/sys","sysfs",0,0);
  load("/failover.ko");load("/net_failover.ko");load("/virtio_net.ko");
  int s=socket(AF_INET,SOCK_DGRAM,0);char n[]="eth0";struct ethtool_channels c={.cmd=ETHTOOL_GCHANNELS};
  for(int i=0;i<100&&channels(s,n,&c);i++)usleep(50000);
  printf("guest: %s has %u of %u combined channels\n",n,c.combined_count,c.max_combined);
  timed("ethtool -L eth0 combined 1",1,s,n);
  timed("ip link set eth0 up",0,s,n);
  printf("guest: end\n");reboot(RB_AUTOBOOT);for(;;)pause();}
