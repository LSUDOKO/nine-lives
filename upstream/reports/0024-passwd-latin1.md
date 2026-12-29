# One byte in /etc/passwd that is not UTF-8 hides every user of the machine from exec

Release: 0.1.26, and `main` at 0fc8f664. 0.1.25 has the same code.

## What happens

A machine whose `/etc/passwd` has a single byte that is not UTF-8, such as a full name in Latin-1 (`jose:x:1001:1001:Jos\xe9:/home/jose:/bin/sh`), has no users as far as init's exec is concerned:

- A lookup of any user by name, as `vx machine exec --user ada` needs, fails as no such user, though `ada` is there and her line is plain ASCII.
- Root, and any user given by number, gets the home `/` in place of its own.

`/etc/group` is read the same way.

## What I expected

Each user is found, as `getent passwd ada` finds it. `vx machine fs` does find it in the same machine, for `files/passwd.rs` reads the same tables as bytes.

## Why

`guest/init/src/users.rs`, `find`:

```rust
let passwd = std::fs::read_to_string(root.join("etc/passwd")).unwrap_or_default();
let group = std::fs::read_to_string(root.join("etc/group")).unwrap_or_default();
```

`read_to_string` fails with `InvalidData` at the first such byte, and `unwrap_or_default` makes an empty table of it. `files::from_tables`, which is called next, takes bytes already. So the mend reads bytes and hands them on.

## The test

`a_byte_that_is_not_utf_8_in_the_tables_hides_no_user` in `users.rs` looks up root and `ada` in such a table. It fails on main and passes with the mend:

```
assertion `left == right` failed
  left: ("/", Err(NoSuchUser("ada")))
 right: ("/root", Ok(1000))
```

Whole output: [before](https://github.com/LSUDOKO/nine-lives/blob/a5241dcd9ba9031fd18c2e6b07c41146a10d1a1f/evidence/found/passwd-latin1-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/a5241dcd9ba9031fd18c2e6b07c41146a10d1a1f/evidence/found/passwd-latin1-after.txt).

## A mend

[The patch, with the test in it](https://github.com/LSUDOKO/nine-lives/blob/a5241dcd9ba9031fd18c2e6b07c41146a10d1a1f/upstream/0024-A-byte-in-etc-passwd-that-is-not-UTF-8-hides-no-user.patch). It applies to 0fc8f664 by itself.

## What was not tried

No machine was started: the test calls init's own lookup on a directory with the two files. `exec`, the tunnels, the machine's command and `told` all go through that function, which I know from reading. The mend leaves a table that cannot be read for another reason as an empty one, as it is now.

All of init's unit tests ran with the mend, in a container without KVM. 24 of them fail there, most of them tests that make a network namespace of their own, and the same 24 fail without the mend.
