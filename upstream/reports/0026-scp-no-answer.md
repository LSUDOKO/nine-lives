# scp -O to a gateway hangs for good after a file that the client could not read whole

Release: 0.1.26, and `main` at 0fc8f664. 0.1.25 has the same code.

## What happens

With OpenSSH's older protocol (`scp -O`, or a client before 9.0), a copy to a machine through a gateway never ends once one file could not be read whole on the client's side, such as a log that is cut while it is copied. The files after it are not sent. A file of sysfs shows it each time, for it says a size of 4096 and gives less:

```
$ scp -O -r /sys/class/net/lo/address next.txt m:/in/
/sys/class/net/lo/address: Broken pipe
(has not ended after 20 s; next.txt is not there)
```

## What I expected

The warning, then `next.txt`, then exit status 1. OpenSSH 9.6p1 gives that when its own `scp -t` stands in the gateway's place ([output](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/scp-no-answer-openssh.txt)).

## Why

`ingress/bin/src/gateway/scp.rs`, `sink`. After a file's bytes the client sends either a zero byte, or a warning (byte 1 and a line) if it could not read them all. It waits for the server's answer in both cases, as the run above shows. The gateway answers only the first:

```rust
(_, Ack::Warning) => {}
```

So the client waits for an answer, and the gateway for the next record. The mend answers after a warning too, with a zero byte or with the gateway's own failure if it had one.

## The test

`a_file_the_client_could_not_read_whole_is_answered_and_the_next_is_received` in `scp.rs` sends what such a client sends. It fails on main and passes with the mend:

```
no answer within 5 s after "he\0\0\0\u{1}scp: log: Broken pipe\n"
```

Whole output: [before](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/scp-no-answer-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/scp-no-answer-after.txt).

## A mend

[The patch, with the test in it](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/upstream/0026-A-gateway-answers-scp-after-a-file-its-client-could-.patch). It applies to 0fc8f664 by itself.

## What was not tried

I also ran OpenSSH 9.6p1's own `scp` against the gateway's `serve`, with a [small stand-in](https://github.com/LSUDOKO/nine-lives/blob/9de177857aadbcfa0e61526d078f75d9ab36edfb/evidence/found/rig/real_scp.rs) for ssh and the gateway's fake init. The output above is from that. With this mend and that of the other fault I found in `scp.rs` it ends with status 1 and `next.txt` is there. No real gateway, ssh connection or machine was part of it, and I did not look at whether a timeout of the connection ends the copy at some later time.

The file that could not be read whole is kept at the size it was said to have, filled up with zeros, as the client sends it. The mend does not change that.

With this mend alone all 156 unit tests of `virtax-ingress` pass.
