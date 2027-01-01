You need a server with an x86-64 processor, `/dev/kvm` and Ubuntu 26.04, which virtax itself asks for. The patch is made for virtax 0.1.30 and does not fit another version.

On a server that runs virtax 0.1.30 already:

```
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
curl -fsSLO https://github.com/LSUDOKO/nine-lives/releases/latest/download/virtax-vmm
sudo ./ninelives install virtax-vmm
```

This loads the kernel module and puts the patched monitor in place. The module needs `make`, `gcc` and the kernel's headers. Without them, or with Secure Boot and no key of your own, the monitor is installed all the same, and the command says so. `--no-module` leaves the module out.

virtax's own monitor is kept beside it. New machines run on the patched one. Machines that run now are left alone, and have no keeper until they are started again or moved.

After an update of the kernel, run `sudo ./ninelives hold` to build the module again.

To go back:

```
sudo ./ninelives undo
```

To build the monitor yourself, run `tools/build`. It fetches virtax's source at its release, checks the commit, and applies the patches.
