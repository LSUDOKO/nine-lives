# `virtax-install up` hands its own standard input to ssh: in a `while read` loop over cluster files, only the first cluster is installed

**virtax 0.1.29**, and `main` at 9cb41d2f, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

A script that keeps several clusters up to date reads their files from a list:

```sh
while read -r cluster; do
    echo "== $cluster"
    virtax-install up "$cluster"
done < clusters
```

With three files in the list, `up` runs for the first. The loop then ends, and nothing says that the other two were left out.

I expected `up` to run for all three. It is given its cluster file by path, so it has no use for its standard input.

A script fed to `bash -s` should lose the rest of its lines the same way. I did not run that one.

### Why

`run` in `installer/src/ssh.rs` (line 346) starts ssh with `.output()` and says nothing of its input. The `output()` of `tokio::process::Command` makes pipes of the two outputs alone. The input is inherited, where that of `std::process::Command` is empty. So ssh gets the installer's own input, reads it, and sends it to a command on the host that never asks for it.

The first such call of a run is the look at the hosts' firewalls (`installer/src/firewall.rs`, line 276), right after the preflight. There are 16 calls of `run` in all. `run_stdin` gives ssh a pipe, and is not affected.

`installer/tests/the_computer_s_ssh.rs` already writes down what each ssh is given on its input. It does not see this, as it starts the installer with an empty input.

### What I ran, and what not

- A new test beside yours, with your stand-in ssh. The installer's input is an open file with two lines. On `main` the firewall look is given both.
- The loop above, with OpenSSH's own `ssh` and `sshd` on one computer. The host behind it is a stand-in: it answers the looks a run begins with, and refuses the rest. So each `up` ends in an error at the first install step, on `main` and with the mend alike. The loop goes on after an error, so that is not what ends it.

I did not install a real cluster, and ran nothing on macOS or Windows.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/a09f95891c1428905a92c1dfe6880495d0eaef4d/evidence/found/installer-input-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/a09f95891c1428905a92c1dfe6880495d0eaef4d/evidence/found/installer-input-after.txt), as text, with the errors that the picture leaves out).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/a09f95891c1428905a92c1dfe6880495d0eaef4d/docs/media/found/found-installer-input.png" width="100%" alt="on main the loop runs up for c1 alone and ends; with the mend it runs for c1, c2 and c3">

With the mend, the other tests of `virtax-install` pass too.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/a09f95891c1428905a92c1dfe6880495d0eaef4d/upstream/0053-The-installer-hands-ssh-an-empty-input-never-its-own.patch), as `git am` takes it. It is one line: `.stdin(Stdio::null())` in `run`.

What it leaves: `up -` still reads the cluster file from standard input to its end, as it should.
