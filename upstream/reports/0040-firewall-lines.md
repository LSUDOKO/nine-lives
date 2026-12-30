# On a single node, the firewall lines virtax-install gives leave out the console's port, and the API's when it is not 7400

**virtax 0.1.27**, and `main` at 14030a01, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25 and 0.1.26 have the same code, by reading.

### What happens

A single node whose control node says where its console and its API listen on the host's address:

```toml
[[control]]
name = "ctl-0"
console_listen = "192.0.2.10:7480"
api_listen = "192.0.2.10:8400"
```

ufw is on there. `virtax-install up` warns that ufw drops "the API's callers", and gives the lines that let them in:

```
ufw allow 7400/tcp; ufw allow 80/tcp; ufw allow 443/tcp; ufw allow 30000:32767/tcp; ...
```

Whoever adds them opens 7400, where nothing listens on the host's address in this file. Port 8400, where the API is, and port 7480, where the console is, stay closed. The lines for firewalld are the same.

With only `console_listen` set, the API's port is right and the console's is missing.

I expected both ports as the file has them, as the installer gives them for a cluster of several hosts.

### Why

`firewall_warnings` in `installer/src/one_host.rs` (line 623) is not given the file. It has the ports 7400, 80 and 443 written in, for ufw (line 641) and for firewalld (line 664), and is told only the spans of the ports range.

For several hosts, `needs` in `installer/src/firewall.rs` takes them from the file, with `api_listen_addr()` and `console_listen_addr()`.

### What I ran, and what not

- A test that runs the installer's own look at the host (`one_host::look`) with the file above, once with ufw on and once with firewalld. Its ssh is a stand-in that answers for the host. On `main` ufw's lines have neither 7480 nor 8400, and the test ends there: that firewalld's lack them too is by reading. With the mend both are right.
- The whole test suite of the installer.

No real host was installed and no real firewall was on: that ufw and firewalld drop what no line lets in is their default, and what the warning itself says.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/2c22ea6ecf1b25f39198ade6f07c0beeb8632106/evidence/found/firewall-lines-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/2c22ea6ecf1b25f39198ade6f07c0beeb8632106/evidence/found/firewall-lines-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/2c22ea6ecf1b25f39198ade6f07c0beeb8632106/docs/media/found/found-firewall-lines.png" width="100%" alt="the look at a single node's host with ufw on: on main the lines given have neither the console's port 7480 nor the API's port 8400 and the test fails; with the mend it passes">

With the mend, all 449 tests of the installer that run here pass. 20 more are marked `ignore`, as on `main`, and were not run: most need root.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/2c22ea6ecf1b25f39198ade6f07c0beeb8632106/upstream/0040-virtax-install-a-single-node-s-firewall-lines-let-in.patch), as `git am` takes it. The lines name the ports the control node listens on at the host's address, or at every address, in place of 7400. With neither setting in the file they are as they are now.

What it leaves: port 53, which these lines do not name either when the ingress node answers DNS on the host's address. By reading, that is no loss, as what the ingress node takes is handed to it at the card, before the host's firewall.
