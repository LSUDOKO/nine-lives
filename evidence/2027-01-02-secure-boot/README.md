# The kernel module under Secure Boot

[Run 53273472737](https://github.com/LSUDOKO/nine-lives/actions/runs/53273472737), the job `secure-boot`, which runs [`prove/secure-boot`](../../prove/secure-boot).

Ubuntu 26.04 in a virtual machine whose firmware checks signatures (QEMU with OVMF), with an owner's key enrolled as `mokutil --import` enrols one. [What the machine said](said.txt):

1. Secure Boot is on, kernel 7.0.0-48-generic.
2. `ninelives hold` built the module through DKMS, and the kernel loaded it, signed with the owner's key.
3. The same module without its signature was refused: "Key was rejected by service".
4. The signed one loaded again.
5. In 20 of 20 rounds, a small KVM machine ran on after every process that held it was killed.

The machine in step 5 is the kernel probe [`prove/probes/kept`](../../prove/probes/kept), not a virtax machine. virtax itself did not run in this test.
