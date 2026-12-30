# vx machine call cannot be stopped with Ctrl-C while the guest service is at work; logs, tunnel, fs read and fs list neither before their answer begins

**virtax 0.1.27**, and `main` at e03ca435, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25 and 0.1.26 have the same code, by reading.

### What happens

```
$ vx machine call m-1 backup /backup.Backup/Run < request
^C^C^C
```

While the operation is at work, Ctrl-C does nothing. `vx` goes on until the service answers, and only then sees the interrupt. The person has to end it another way, such as `kill` from a second terminal.

The same is true of `vx machine logs`, `vx machine tunnel MACHINE PORT`, `vx machine fs read` and `vx machine fs list`, for as long as their answer has not begun.

I expected exit code 130 at once, as these commands give when the interrupt comes later, between two pieces of the answer.

### Why

In `cli/src/inside.rs`, `Call` listens for the interrupt first (line 673). From then on SIGINT does not end the process by itself. Then it waits for the call to be answered (`.call(..).await?`, line 709) with nothing beside it that looks at the interrupt. Only the loop after it does.

For `call` that wait is the whole of the work. By reading, control and init pass on the service's answer only once it begins, and an operation with one answer begins it when it is done.

The others are built alike: `Logs` (line 361), `Tunnel` (line 534), and `Read` and `List` in `cli/src/files.rs` (lines 273 and 813). `Logs` has it once more where a followed log is followed again (lines 374 to 376), by reading.

### What I ran, and what not

- A test that runs the real `vx` against a stand-in for the control node, which takes each of the five calls and does not begin to answer. `vx` is sent SIGINT once the stand-in has the call. On `main` all five still run 5 s after.
- The whole test suite of the CLI.

No real cluster and no real guest service was asked. A followed log that is interrupted while it is followed again has no test.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/4be188f97f90696ec60fa00e32050581bc9e4615/evidence/found/interrupted-early-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/4be188f97f90696ec60fa00e32050581bc9e4615/evidence/found/interrupted-early-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/4be188f97f90696ec60fa00e32050581bc9e4615/docs/media/found/found-interrupted-early.png" width="100%" alt="five vx commands interrupted before their answer begins: on main each is still running after 5 s; with the mend each ends with exit code 130">

With the mend, all 290 tests of the CLI pass.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/4be188f97f90696ec60fa00e32050581bc9e4615/upstream/0036-An-interrupt-ends-vx-also-before-the-answer-to-its-c.patch), as `git am` takes it. The interrupt is waited for beside the opening of each of the five calls, and beside a log's following again. What it leaves: a call that is interrupted is given up as `vx` ends, and whether the service then stops its work is up to the service.
