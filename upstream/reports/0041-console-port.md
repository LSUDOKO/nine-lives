# virtax-install takes a single node whose console or API listens on a port the ingress node takes, and it is never reached from outside

**virtax 0.1.27**, and `main` at 14030a01, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25 and 0.1.26 have the same code, by reading.

### What happens

The starter file for a single node, with the console put on the usual port of a web page:

```toml
[[control]]
name = "ctl-0"
console_listen = "192.0.2.10:80"
```

The starter's range for hosts gives the ingress node ports 80 and 443 of the same address. `virtax-install up` says nothing of it and goes on. The console then listens on port 80 of the host, but what arrives there from outside is handed to the ingress node, so the console is never reached at the address the file gives it.

The next `up` does see it, and refuses the host over virtax's own console: "the ingress node is to take 80/tcp (hosts), 443/tcp (hosts) of the host's address, where the host itself listens: virtax-console on 192.0.2.10:80/tcp; stop that program listening there, ...".

The same is true of port 443, of `api_listen`, and of port 53 when the ingress node answers DNS on the address.

I expected the first `up` to refuse the file, as it does when the range for ports holds the console's or the API's port.

### Why

In `installer/src/one_host.rs`, `place` looks for the API's and the console's port in the spans of the ports range only. The ports the ingress node takes for itself (`ingress_own_ports`: 80, 443 and 53) are compared only with what listens on the host already, in `look`. On a first run that is not yet the console.

The ingress node hands them over as soon as it holds the address, with or without a host made (`handed` in `ingress/bin/src/public.rs`). `ingress/bin/src/single_node.rs` says of a listener of the host's own on these ports that it "would never be reached".

### What I ran, and what not

- A test that gives `place` the starter file with the console at port 443 of the address, at port 80 of every address and at port 53 beside DNS, and with the API at port 443. On `main` all four are let through. It also checks that a console at port 7480, or at port 443 of 127.0.0.1, is let through, and that the installer's own check of the host names a console listening on port 443, which is what the next run meets.
- By a run of its own, that the rest of the installer takes the first of these files too: it is valid after `place`, and is written into the nodes' configuration.
- The whole test suite of the installer.

No real host was installed. That the console is not reached from outside, and that the next run refuses, is by reading.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/2c22ea6ecf1b25f39198ade6f07c0beeb8632106/evidence/found/console-port-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/2c22ea6ecf1b25f39198ade6f07c0beeb8632106/evidence/found/console-port-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/2c22ea6ecf1b25f39198ade6f07c0beeb8632106/docs/media/found/found-console-port.png" width="100%" alt="a single node's console at ports 443, 80 and 53 and its API at port 443: on main all four are let through and the test fails; with the mend each is refused and the test passes">

With the mend, all 449 tests of the installer that run here pass. 20 more are marked `ignore`, as on `main`, and were not run: most need root.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/2c22ea6ecf1b25f39198ade6f07c0beeb8632106/upstream/0041-virtax-install-a-single-node-s-console-and-API-liste.patch), as `git am` takes it. `place` refuses `console_listen` and `api_listen` at a port the ingress node takes, on the host's address or on every address, and names the port and what takes it. What it leaves: a dry run says nothing of it, as it reaches no host and does not come to `place`.
