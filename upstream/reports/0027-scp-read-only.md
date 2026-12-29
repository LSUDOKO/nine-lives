# scp -O -r of a directory without write permission through a gateway leaves out all that is in it, for a user other than root

Release: 0.1.26, and `main` at 0fc8f664. 0.1.25 has the same code.

## What happens

`scp -O -r` sends a directory whose mode has no write bit for its owner, such as 0555. A machine's user other than root gets the directory, empty: each file in it is refused. Go's module cache is full of such directories.

```
$ scp -O -r mod m:/in/
scp: /in/mod/pkg/a.go: the machine's user may not do this here
$ echo $?
1
```

## What I expected

The directory with its files, and mode 0555. OpenSSH 9.6p1 gives that when its own `scp -t`, run as `nobody`, stands in the gateway's place ([output](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/scp-read-only-openssh.txt)).

## Why

`ingress/bin/src/gateway/scp.rs`: `made_directory` makes the directory with the very mode that was sent, before anything in it is received. The user then may not write in their own directory. Root may, so it does not show there.

The mend makes such a directory with the owner's bits added, and sets the mode that was sent at the directory's end, with its times. The code for the times (`-p`) already waits until then.

## The test

`a_directory_that_is_not_writable_is_received_with_what_is_in_it` in `scp.rs`. It has to be run as a user other than root, for as root it passes on main too. As `nobody` it fails on main and passes with the mend:

```
refused after "xyz\0": scp: /in/sub/b: the machine's user may not do this here
```

Whole output: [before](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/scp-read-only-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/scp-read-only-after.txt).

## A mend

[The patch, with the test in it](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/upstream/0027-A-gateway-gives-a-directory-received-by-scp-its-mode.patch). It applies to 0fc8f664 by itself.

## What was not tried

I also ran OpenSSH 9.6p1's own `scp` as `nobody` against the gateway's `serve`, with a [small stand-in](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/rig/real_scp.rs) for ssh and the gateway's fake init. The output above is from that. With this mend and that of the other fault I found in `scp.rs` it ends with status 0, and the file is there under a directory of mode 0555. No real gateway or machine was part of it.

A copy that breaks off leaves such a directory writable by its owner. An init from before `set` refuses the last step, so there the copy says a failure for the directory, with the files in it.

With this mend alone all 156 unit tests of `virtax-ingress` pass, as root. The scp tests pass as `nobody` too.
