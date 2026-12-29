# A name server that answers SERVFAIL or REFUSED ends a machine's lookup: the next one of name_servers is never asked

**virtax 0.1.26**, and `main` at 8b14ca6b, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24 and 0.1.25 have the same code.

### What happens

A cluster has two name servers, as the example has: `name_servers = ["1.1.1.1", "8.8.8.8"]`. The first is up but cannot answer: it says SERVFAIL, REFUSED or NOTIMP. Every machine's lookup of an outside name then fails, though the second knows the name. It is never asked.

When the first is down, the second is asked, and the lookup works. So a name server that is half broken is worse than one that is gone.

I expected the next one to be asked. glibc does so with two `nameserver` lines, for all three codes. For NXDOMAIN it stops, as that is an answer. Control does the same for its own lookups: `ask` in `control/bin/src/world.rs` takes NOERROR and NXDOMAIN, and goes on to the next resolver for any other code (line 164).

### Why

`worker/bin/src/dns.rs`: `forward` returns whatever the first name server sends back (line 405). It goes to the next only when one cannot be reached or does not answer in time.

A program in the machine cannot make up for it: the one name server the machine is given is its gateway (`worker/bin/src/inside.rs`, line 197).

### What I ran, and what not

- A test of `forward` with two name servers on loopback, over UDP and over TCP. On `main` 8 of its 12 cases are wrong: SERVFAIL, REFUSED and NOTIMP before a NOERROR, and SERVFAIL before an NXDOMAIN, by each transport.
- glibc's own resolver with two such servers, to see what it does.

No machine was started, and no real name server was made to fail.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/ab48b0a2724b07add9a221eba6519fbbb1b1c7b7/evidence/found/next-name-server-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/ab48b0a2724b07add9a221eba6519fbbb1b1c7b7/evidence/found/next-name-server-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/ab48b0a2724b07add9a221eba6519fbbb1b1c7b7/docs/media/found/found-next-name-server.png" width="100%" alt="two name servers, the first failing: glibc gets the address from the second, virtax on main hands back the failure; with the mend the test passes">

With the mend, 34 of the 35 `dns::` tests of the worker that ran pass. The other one asks a name server over IPv6 and fails here without it too, as this container has no IPv6.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/ab48b0a2724b07add9a221eba6519fbbb1b1c7b7/upstream/0032-A-name-server-that-says-it-cannot-answer-is-passed-o.patch), as `git am` takes it. An answer of SERVFAIL, NOTIMP or REFUSED is kept, and the next name server is asked. When none does better, the machine gets the first one kept. NXDOMAIN is still an answer and ends the search. What it leaves: a name that fails at every name server now takes one question to each of them.
