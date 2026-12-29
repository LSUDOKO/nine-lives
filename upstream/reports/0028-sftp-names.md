# SFTP through a gateway changes names that are not UTF-8: scp makes one file of two and says nothing, and cannot fetch what it lists

**virtax 0.1.26**, and `main` at 8b6ae71f, where I ran the tests. The code named here is the same in 0.1.25 and in `main` at 49bfb33f; the lines are of `main` at 49bfb33f, the newest as I write.

### What happens

A name on Linux is bytes, and old archives and trees often have names in Latin-1. OpenSSH's `scp` and `sftp` send and take them as they are. Through a gateway each byte that is not UTF-8 becomes U+FFFD, both ways.

`mine` holds two files, `caf\350.txt` and `caf\351.txt` (è and é in Latin-1). One arrives, under a third name, and `scp` ends with 0:

```
$ scp -r mine m:/in
$ echo $?
0
$ ls -b /in/mine     # in the machine
caf\357\277\275.txt
```

The other way, a file is listed under a name it does not have, so it cannot be fetched, renamed or removed:

```
$ scp -r m:/notes .
scp: remote open "/notes/caf\357\277\275.txt": No such file or directory
```

I expected the names as they are, both ways. SFTP version 3 sends a name as bytes, and virtax's init takes them so already: its test `names_that_are_not_utf8_work_everywhere` asks for it.

### Why

- `Cargo.toml` (line 127): `russh-sftp = "4"`, without its feature `raw-string`. `SftpString` is then a `String`, and the crate reads and writes it lossy, as its own comment says: "Lossy for non-UTF-8 bytes, the `raw-string` feature replaces it with a wrapper that keeps them as is".
- `ingress/bin/src/gateway/sftp.rs`: `text` (line 285) makes a name lossy once more, with `String::from_utf8_lossy`. `readdir`, `realpath` and `readlink` answer with it.

### What I ran, and what not

A test that speaks SFTP's own bytes to the gateway's `serve`; and OpenSSH 9.6p1's own `scp` against the same `serve`, with a [small stand-in](https://github.com/LSUDOKO/nine-lives/blob/e3454fda1bc6cb9488496ce4f69841f5c5c90c7d/evidence/found/rig/real_sftp.rs) for ssh and the gateway's fake init. No real gateway or machine was part of it.

### As a terminal shows it

The test and the two copies on `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/e3454fda1bc6cb9488496ce4f69841f5c5c90c7d/evidence/found/sftp-names-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/e3454fda1bc6cb9488496ce4f69841f5c5c90c7d/evidence/found/sftp-names-after.txt), as text). `ls -b` writes a byte as three octal digits.

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/e3454fda1bc6cb9488496ce4f69841f5c5c90c7d/docs/media/found/found-sftp-names.png" width="100%" alt="cargo test of the gateway and two runs of scp: on main one file cannot be fetched and two files arrive as one; with the mend all names are as they were">

Of the 164 unit tests of `virtax-ingress`, 163 pass with the mend. The other, `a_control_node_at_an_ipv6_address_is_dialled`, fails here without it too, as this container has no IPv6.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/e3454fda1bc6cb9488496ce4f69841f5c5c90c7d/upstream/0028-SFTP-takes-and-gives-a-name-that-is-not-UTF-8-as-it-.patch), as `git am` takes it. It turns `raw-string` on, and `text` gives the bytes as they are: two lines beside the test. What it leaves: files that were sent before keep the names they got.
