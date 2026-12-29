# scp -O -r of a directory without write permission through a gateway leaves out all that is in it, for a user other than root

**virtax 0.1.26**, and `main` at 0fc8f664, where I ran the tests. The code named here is the same in 0.1.25 and in `main` at 8a60f95d; the lines are of `main` at 8a60f95d, the newest as I write.

### What happens

`scp -O -r` sends a directory whose mode has no write bit for its owner, such as 0555; Go's module cache is full of them. A machine's user other than root gets the directory, but empty: each file in it is refused.

```
$ scp -O -r mod m:/in/
scp: /in/mod/pkg/a.go: the machine's user may not do this here
$ echo $?
1
```

I expected the directory with its files, and mode 0555. OpenSSH 9.6p1 gives that when its own `scp -t`, run as `nobody`, stands in the gateway's place ([output](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/scp-read-only-openssh.txt)).

### Why

`ingress/bin/src/gateway/scp.rs`: `made_directory` (line 518) makes the directory with the very mode that was sent, before anything in it is received. The user then may not write in their own directory. Root may, so it does not show there.

### What I ran, and what not

A test, which has to be run as a user other than root, for as root it passes on `main` too; and OpenSSH 9.6p1's own `scp` as `nobody` against the gateway's `serve`, with a [small stand-in](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/rig/real_scp.rs) for ssh and the gateway's fake init. No real gateway or machine was part of it.

### As a terminal shows it

The test on `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/scp-read-only-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/scp-read-only-after.txt), as text): The mends of both faults I found in `scp.rs` were in for the run after; each was also tried alone, and all 156 unit tests of `virtax-ingress` pass with it.

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/52dd4bb7da8a388ce4e792fbb3352837e16a1587/docs/media/found/found-scp-read-only.png" width="100%" alt="cargo test of the gateway and a run of scp as nobody: on main the directory arrives empty and scp ends with status 1; with the mend the file is there and it ends with status 0">

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/upstream/0027-A-gateway-gives-a-directory-received-by-scp-its-mode.patch), as `git am` takes it. Such a directory is made with the owner's bits added, and is given the mode that was sent at its end, with its times. What it leaves: a copy that breaks off leaves the directory writable by its owner, and an init from before `set` refuses the last step, so there the copy says a failure for the directory, with the files in it.
