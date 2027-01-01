# scp -O to a gateway hangs after a file that the client could not read whole

**virtax 0.1.26**, and `main` at 0fc8f664, where I ran the tests. The code named here is the same in 0.1.25 and in `main` at 8a60f95d; the lines are of `main` at 8a60f95d, the newest as I write.

### What happens

With OpenSSH's older protocol (`scp -O`, or a client before 9.0), a copy to a machine through a gateway hangs once one file could not be read whole on the client's side, such as a log that is cut while it is copied. The files after it are not sent. A file of sysfs shows it each time, for it says a size of 4096 and gives less:

```
$ scp -O -r /sys/class/net/lo/address next.txt m:/in/
/sys/class/net/lo/address: Broken pipe
(has not ended after 20 s; next.txt is not there)
```

I expected the warning, then `next.txt`, then exit status 1. OpenSSH 9.6p1 gives that when its own `scp -t` stands in the gateway's place ([output](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/scp-no-answer-openssh.txt)).

### Why

`ingress/bin/src/gateway/scp.rs`, `sink`. After a file's bytes the client sends either a zero byte, or a warning (byte 1 and a line) if it could not read them all, and waits for an answer in both cases. The gateway answers only the first; for the other, line 500 is `(_, Ack::Warning) => {}`. So the client waits for an answer, and the gateway for the next record.

### What I ran, and what not

A test that sends what such a client sends, and OpenSSH 9.6p1's own `scp` against the gateway's `serve`, with a [small stand-in](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/rig/real_scp.rs) for ssh and the gateway's fake init. No real gateway, ssh connection or machine was part of it, and I did not look at whether a timeout of the connection ends the copy later.

### As a terminal shows it

The test on `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/scp-no-answer-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/evidence/found/scp-no-answer-after.txt), as text). The mends of both faults I found in `scp.rs` were in for the run after; each was also tried alone, and all 156 unit tests of `virtax-ingress` pass with it.

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/52dd4bb7da8a388ce4e792fbb3352837e16a1587/docs/media/found/found-scp-no-answer.png" width="100%" alt="cargo test of the gateway and a run of scp: on main scp has not ended after 20 s and next.txt is missing; with the mend it ends with status 1 and next.txt is there">

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/52dd4bb7da8a388ce4e792fbb3352837e16a1587/upstream/0026-A-gateway-answers-scp-after-a-file-its-client-could-.patch), as `git am` takes it. The gateway answers after a warning too, with a zero byte or with its own failure if it had one. The file that could not be read whole is kept at the size it was said to have, filled up with zeros, as the client sends it; the mend does not change that.
