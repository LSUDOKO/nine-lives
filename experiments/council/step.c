/* Run a portable real-mode guest for one turn. Two logical CPUs share a
 * mutable page. The code page is immutable by construction of this program.
 * No interrupt controller, devices, FPU or guest-supplied code. */
#include <linux/kvm.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

#define CHECK(expr) do { if (!(expr)) { perror(#expr); exit(1); } } while (0)
int main(int argc, char **argv) {
    unsigned id, ax, ip, flags;
    unsigned char *ram = mmap(NULL, 8192, PROT_READ|PROT_WRITE,
                              MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
    CHECK(ram != MAP_FAILED);
    CHECK(scanf("%u%u%u%u\n", &id,&ax,&ip,&flags) == 4);
    CHECK(id < 2 && ax < 65536 && (ip == 0 || ip == 6) && flags < 4096);
    /* Input page as hex, so whitespace in the page is never consumed. */
    for (int i=0; i<4096; i++) CHECK(scanf("%2hhx",ram+4096+i)==1);
    /* inc ax; add [0x1000],ax; hlt; jmp 0 */
    const unsigned char code[]={0x40,0x01,0x06,0x00,0x10,0xf4,0xeb,0xf8};
    memcpy(ram,code,sizeof code);
    CHECK(argc==2);
    int kvm=atoi(argv[1]);
    CHECK(kvm>=0 && ioctl(kvm,KVM_GET_API_VERSION,0)==KVM_API_VERSION);
    int vm=ioctl(kvm,KVM_CREATE_VM,0);
    CHECK(vm>=0);
    CHECK(ioctl(vm,KVM_SET_TSS_ADDR,0xfffbd000UL)==0);
    struct kvm_userspace_memory_region region={
        .slot=0,.flags=KVM_MEM_LOG_DIRTY_PAGES,.guest_phys_addr=0,
        .memory_size=8192,.userspace_addr=(uintptr_t)ram};
    CHECK(ioctl(vm,KVM_SET_USER_MEMORY_REGION,&region)==0);
    int cpu=ioctl(vm,KVM_CREATE_VCPU,(unsigned long)id);
    CHECK(cpu>=0);
    int size=ioctl(kvm,KVM_GET_VCPU_MMAP_SIZE,0);
    CHECK(size>0);
    struct kvm_run *run=mmap(NULL,size,PROT_READ|PROT_WRITE,MAP_SHARED,cpu,0);
    CHECK(run!=MAP_FAILED);
    struct kvm_sregs s;
    CHECK(ioctl(cpu,KVM_GET_SREGS,&s)==0);
    s.cs.base=0; s.cs.selector=0;
    CHECK(ioctl(cpu,KVM_SET_SREGS,&s)==0);
    struct kvm_regs r={.rax=ax,.rip=ip,.rflags=flags};
    CHECK(ioctl(cpu,KVM_SET_REGS,&r)==0);
    CHECK(ioctl(cpu,KVM_RUN,0)==0 && run->exit_reason==KVM_EXIT_HLT);
    CHECK(ioctl(cpu,KVM_GET_REGS,&r)==0 && r.rip==6);
    unsigned long dirty=0;
    struct kvm_dirty_log log={.slot=0,.dirty_bitmap=&dirty};
    CHECK(ioctl(vm,KVM_GET_DIRTY_LOG,&log)==0);
    fprintf(stderr,"KVM dirty bitmap %lu\n",dirty);
    /* Some hosts conservatively mark the code page too. Compare it below. */
    CHECK(dirty==2 || dirty==3);
    CHECK(!memcmp(ram,code,sizeof code));
    for (int i=(int)sizeof code; i<4096; i++) CHECK(ram[i]==0);
    printf("%llu %llu %llu %lu\n",r.rax,r.rip,r.rflags,dirty);
    for(int i=4096;i<8192;i++) printf("%02x",ram[i]);
    puts("");
    fflush(stdout);
    /* Retain all KVM descriptors until the caller retires or kills us. */
    while(getchar()!=EOF) {}
    return 0;
}
