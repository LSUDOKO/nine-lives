# One byte in /etc/passwd that is not UTF-8 hides every user of the machine from exec

**virtax 0.1.26**, and `main` at 0fc8f664, where I ran the tests. The code named here is the same in 0.1.25 and in `main` at 8a60f95d; the lines are of `main` at 8a60f95d, the newest as I write.

### What happens

A machine's `/etc/passwd` has one byte that is not UTF-8, such as a full name in Latin-1 (`jose:x:1001:1001:Jos\xe9:/home/jose:/bin/sh`). For init's exec the machine then has no users at all:

- A user asked for by name, as with `vx machine exec --user ada`, is no such user, though `ada` is there and that line is plain ASCII.
- Root, and any user given by number, gets the home `/` in place of its own.

`/etc/group` is read the same way. `vx machine fs` does find `ada` in such a machine, for `files/passwd.rs` reads the same tables as bytes.

### Why

`guest/init/src/users.rs`, `find` (lines 18 and 19): `std::fs::read_to_string(..).unwrap_or_default()`. It fails at the first such byte, and an empty table is made of the failure. `files::from_tables`, which is called next, takes bytes already.

### What I ran, and what not

The test calls init's own lookup on a directory with the two files; no machine was started. That `exec` goes through this lookup, and what `vx machine fs` does, I know from reading. All of init's unit tests ran with the mend in a container without KVM: 24 fail there, most of them tests that make a network namespace, and the same 24 fail without the mend.

### As a terminal shows it

The test on `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/passwd-latin1-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/passwd-latin1-after.txt), as text):

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/52dd4bb7da8a388ce4e792fbb3352837e16a1587/docs/media/found/found-passwd-latin1.png" width="100%" alt="cargo test of init: on main the user ada is not found and root's home is /; with the mend the test passes">

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/upstream/0024-A-byte-in-etc-passwd-that-is-not-UTF-8-hides-no-user.patch), as `git am` takes it. The tables are read as bytes. A table that cannot be read for another reason is still taken as empty, as now.
