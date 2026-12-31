# A tunnel to a unix socket whose queue is full never ends, and holds a thread of init after the caller has gone: after 520 of them another socket is not reached either

**virtax 0.1.29**, and `main` at 068ff2b7, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

A service in a machine listens on a unix socket and hangs, so its queue of waiting connections fills up. Someone forwards to that socket, as with `ssh -L 8080:/run/app.sock`.

- To a port in that state, init answers after 10 seconds: "no answer from 127.0.0.1:… within 10 seconds".
- To a socket, it never answers. I waited 20 seconds, as root's tunnel and as a user's.

When the caller gives up, init's thread stays in the connect for as long as the service hangs. After 520 such tunnels, a tunnel to **another** socket, whose service is well, got no answer in 20 seconds either.

I expected a socket to have the same patience as a port.

### Why

`Socket::connect` (line 134) and `connect_as` (line 357) in `guest/init/src/tunnel.rs` call `std::os::unix::net::UnixStream::connect`, which blocks while the listener's queue is full. `PATIENCE` (line 30) is used for the ports alone.

Both run in `spawn_blocking`, and a call there is not ended when its caller goes. The runtime has tokio's usual limit of 512 such threads, so the next call waits for one that never comes free. By reading, starting an exec (`exec.rs`) and reading a piece of an open file (`files.rs`) use the same threads; I did not run those.

### What I ran, and what not

Two new tests beside yours in `guest/init/tests/tunnel.rs`, with the real init program on one computer:

- a port and a socket, each with a full queue: how long until the tunnel is answered.
- 520 tunnels to the full socket, each given up after a second, then one to a socket that answers.

I started no machine, and did not go through the SSH gateway. The 520 came all at once here. In use they would add up over time, one for each try.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/4e0dbc05cf016126a9fb93036dbe714b1678ad8c/evidence/found/full-queue-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/4e0dbc05cf016126a9fb93036dbe714b1678ad8c/evidence/found/full-queue-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/4e0dbc05cf016126a9fb93036dbe714b1678ad8c/docs/media/found/found-full-queue.png" width="100%" alt="on main the port is answered after 10 s and the socket not in 20 s, nor another socket after 520 tunnels given up; with the mend all are answered within 10 s">

Six other tests of `virtax-init` fail in my container, the same six with and without the mend. The rest pass.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/4e0dbc05cf016126a9fb93036dbe714b1678ad8c/upstream/0056-A-tunnel-to-a-socket-whose-queue-is-full-is-answered.patch), as `git am` takes it. Both places connect through one function that first sets the socket's send timeout (`SO_SNDTIMEO`) to `PATIENCE`. Linux holds a connect to a unix socket to that time and ends it with `EAGAIN`, which is told as "no answer from the socket within 10 seconds".

What it leaves: a caller that goes earlier still leaves its thread for up to those 10 seconds. So 512 tries within 10 seconds make the next one wait, 9 seconds in the test.
