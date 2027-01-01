# `vx machine tunnel --listen` out of open files writes some 290,000 warnings a second and takes a whole processor

**virtax 0.1.29**, and `main` at 9cb41d2f, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same line, by reading.

### What happens

Each connection to `--listen` takes one of the files `vx` may have open. A shell on Linux usually gives a program 1024. A load test, or a browser and a pool of connections or two, can ask for more than that.

From then on, and for as long as the connections stay open, `vx` writes this line over and over, as fast as it can:

```
warning: a connection could not be taken: Too many open files (os error 24)
```

| files | connections | warnings in 3 seconds | processor time in them |
|---|---|---|---|
| 64 | 80 | 865,590 | 3.01 s |
| 1024 | 1100 | 897,067 | 3.00 s |

At a terminal everything above is scrolled away. With standard error in a file, that rate is more than 20 MB a second (the line is 76 bytes).

I expected the warning once, or now and then, and `vx` idle until a connection ends.

### Why

`listening` in `cli/src/inside.rs` (line 705) writes the warning and goes straight back to `accept`. The connection it could not take still waits in the listener's queue, so `accept` fails again at once.

Two others of your loops wait here: the ingress node's for hosts (`ingress/bin/src/proxy.rs`, line 157) and init's (`guest/init/src/tunnel.rs`, line 1159), each 100 ms.

### What I ran, and what not

A new test, on Linux: `vx` with a limit of 64 open files, a fake API as in your tunnel tests, and 80 connections held open. It counts the warnings and reads the processor time from `/proc`. I ran it again by hand with 1024 files and 1100 connections.

It also checks what goes right: once the others have ended, the last connection is carried. That holds on `main` too.

I did not run it on macOS or Windows, nor against a real cluster.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/a09f95891c1428905a92c1dfe6880495d0eaef4d/evidence/found/tunnel-full-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/a09f95891c1428905a92c1dfe6880495d0eaef4d/evidence/found/tunnel-full-after.txt), as text). A clock tick is 10 ms.

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/a09f95891c1428905a92c1dfe6880495d0eaef4d/docs/media/found/found-tunnel-full.png" width="100%" alt="on main 865590 warnings in 3 seconds with 64 files and 897067 with 1024, each with a whole processor; with the mend none in those seconds and 1 clock tick">

With the mend, all 297 tests of `virtax-cli` pass.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/a09f95891c1428905a92c1dfe6880495d0eaef4d/upstream/0054-vx-waits-a-moment-before-it-tries-again-to-take-a-co.patch), as `git am` takes it. `vx` waits 100 ms before it tries again, as the other two do, and says the warning once until a connection is taken again.

What it leaves: the limit itself. Connections past it wait until others end. Ctrl-C may be heard up to 100 ms later while `vx` waits.
