# vx machine tunnel --listen: a tunnel that breaks ends the local connection cleanly, so half a download looks whole

**virtax 0.1.27**, and `main` at e03ca435, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25 and 0.1.26 have the same code, by reading.

### What happens

A program is connected through `vx machine tunnel m-1 80 --listen 8080` and reads what the machine sends. Partway, the tunnel breaks: the service's connection is reset, or the worker or the control node goes.

- The program reads what had come, and then a clean end, the same as when the service has sent everything. One that takes the end for the end of the data, as with `nc` or an HTTP answer without a length, keeps half and sees no error.
- `vx` says nothing of it while the program still holds its connection.

I expected the connection to be reset. `vx` keeps to that the other way round: when the local connection fails, it sends a cut, "which resets the machine's end, never an end" (`tunnel_cut`, `cli/src/inside.rs`), and `cli/tests/tunnel_listened.rs` holds it to that. Without `--listen`, a tunnel that breaks ends `vx` with the failure.

### Why

`carry` in `cli/src/inside.rs`:

1. `answers.message().await?` (line 502) leaves the half that writes to the local connection when the tunnel fails. That half is dropped, and dropping it shuts down what it writes: an end.
2. `tokio::join!(up, down)` (line 516) waits for the other half too, which reads until the program closes. Only then is the failure given back, and the warning "a tunnel failed" written.

### What I ran, and what not

- A test that runs the real `vx` against a stand-in for the control node, which sends `half` and then ends the service's side, or fails the tunnel. On `main` the program reads the same in both cases, and `vx` says nothing for the second I waited.
- The whole test suite of the CLI.

No real cluster was asked. That init fails the tunnel when the service's connection breaks is by reading `guest/init/src/tunnel.rs` ("the connection broke").

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/4be188f97f90696ec60fa00e32050581bc9e4615/evidence/found/tunnel-broken-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/4be188f97f90696ec60fa00e32050581bc9e4615/evidence/found/tunnel-broken-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/4be188f97f90696ec60fa00e32050581bc9e4615/docs/media/found/found-tunnel-broken.png" width="100%" alt="on main a tunnel that breaks gives the local connection a clean end, as a service that ends does; with the mend it is reset and vx warns that a tunnel failed">

With the mend, all 290 tests of the CLI pass.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/4be188f97f90696ec60fa00e32050581bc9e4615/upstream/0037-A-tunnel-that-breaks-resets-the-connection-vx-carrie.patch), as `git am` takes it. When the tunnel fails, the local connection is closed with a linger of zero, which resets it, and `vx` warns at once. A service that ends what it sends still gives a clean end. What it leaves: a tunnel that cannot be opened at all still closes the local connection cleanly, with the warning.
