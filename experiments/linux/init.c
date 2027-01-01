// A synthetic RAM-only service. No helper for checkpoint or recovery.
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/mount.h>
#include <sys/random.h>
#include <termios.h>
#include <stdint.h>
int main(void) {
    struct termios t;
    if (mount("proc","/proc","proc",0,NULL) || tcgetattr(0,&t)) {perror("console"); return 1;}
    cfmakeraw(&t);
    if(tcsetattr(0,TCSANOW,&t)) return 2;
    char boot[48];
    FILE *f=fopen("/proc/sys/kernel/random/boot_id","r");
    if(!f || fscanf(f,"%47s",boot)!=1) return 3;
    fclose(f);
    unsigned long seed;
    if(getrandom(&seed,sizeof(seed),0)!=sizeof(seed)) return 4;
    setbuf(stdout,NULL);
    unsigned n=0;
    uint64_t total=0;
    for (;;) {
        printf("STATE %s %016lx %ld %u %lu\n",boot,seed,sysconf(_SC_NPROCESSORS_ONLN),n,total);
        int v=getchar();
        if(v<1) return 5;
        total+=v;
        ++n;
    }
}
