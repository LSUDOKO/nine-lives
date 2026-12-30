# virtax-install says "Broken pipe" in place of ssh's reason when a host cannot be reached at the install step

**virtax 0.1.27**, and `main` at 4598eeee, where I ran the tests; the installer is the same at 6d0c7cd9, the newest as I write. The lines are of `main`. 0.1.24, 0.1.25 and 0.1.26 have the same code, by reading.

### What happens

A host passes the preflight and cannot be reached any more when its turn to be installed comes: it restarts, its network goes, or its sshd refuses the connection. The reason given is then (here with the address of my test)

```
failed to stream stdin over ssh to ssh://127.0.0.1:1: Broken pipe (os error 32)
```

ssh had said why, and that is lost:

```
ssh: connect to host 127.0.0.1 port 1: Connection refused
```

I expected ssh's own words, as the run gives them at every step that sends less.

### Why

In `installer/src/ssh.rs`, `run_stdin` writes the whole script to ssh and gives up if that fails (lines 381 to 386). ssh's status and what it wrote to stderr are read only after that (line 388), so they are never read here.

An ssh that cannot connect ends without reading its input. A short script fits in the pipe (64 KiB on Linux), so the write succeeds and the reason is said. `install-node.sh` is 125,864 bytes and does not fit. `run_node_installer` (`installer/src/up.rs`, line 3419) sends it this way for every node it installs or updates.

The preflight's scripts fit in the pipe, so a host that is down from the start is said rightly.

### What I ran, and what not

- A test that calls `run_stdin` with the computer's own ssh, to a port where nothing listens. Sent 5 bytes, it says "Connection refused". Sent `install-node.sh`, it says "Broken pipe".
- The whole test suite of the installer.

No whole run of virtax-install was made against a host that goes away between its steps. That a run comes to this is by reading. Of ssh's reasons I tried only the refused connection.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/3c7f83c0d3994dbdb5a9cf0565386eaa2b9c20ea/evidence/found/ssh-says-why-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/3c7f83c0d3994dbdb5a9cf0565386eaa2b9c20ea/evidence/found/ssh-says-why-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/3c7f83c0d3994dbdb5a9cf0565386eaa2b9c20ea/docs/media/found/found-ssh-says-why.png" width="100%" alt="install-node.sh sent by ssh to a port where nothing listens: on main the error is Broken pipe and the test fails; with the mend it is ssh's Connection refused and the test passes">

With the mend, all 443 tests of the installer that run here pass. 20 more are marked `ignore`, as on `main`, and were not run: most need root.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/3c7f83c0d3994dbdb5a9cf0565386eaa2b9c20ea/upstream/0039-virtax-install-a-host-that-cannot-be-reached-is-said.patch), as `git am` takes it. `run_stdin` keeps the outcome of the write, waits for ssh to end, and says ssh's status and words when it failed. Only when ssh ended well is a failed write itself the error, as now.
