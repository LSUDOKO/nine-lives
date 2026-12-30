# A fabric link whose BFD check failed once carries nothing ever after when the switch comes back without BFD, and is said to be up

**virtax 0.1.28**, and `main` at 9e51d3f8, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24, 0.1.25, 0.1.26 and 0.1.27 have the same code, by reading.

### What happens

A host is an endpoint in an EVPN fabric, and its switch runs BFD.

1. The switch falls silent, as at a reboot or an upgrade. The check fails, the session ends, and the host's routes over that link are taken away. That is right.
2. The switch comes back without BFD: turned off, not configured again, or its daemon not started.
3. The BGP session comes up again, and the switch tells its routes. The host puts none of them back, for as long as the speaker runs and BFD does not come up.

Meanwhile the speaker says that the link is up. By reading, the worker then logs "the link's session to its switch is up, and has held" after ten seconds. So nothing tells the operator that the link carries nothing. With two links the host is left with one, and once both switches have been through this, it has no route to any other endpoint.

I expected the link to carry again on its session alone, as it does for a switch that never ran BFD. The comment on `Rib::new` in `fabric/src/rib.rs` (line 98) says so: "A link's check counts as passed until BFD says otherwise, so that a switch without BFD is spoken to on its session alone."

### Why

A link carries when its session, its carrier and its check are all good (line 43). The check starts as passed (line 71). A failed check sets it to false (`checked`, line 142), and only a later "up" from BFD sets it back. The session that comes up (`session`, line 124) sets its own part and leaves the check as it was, though the failure ended the session before it.

An admin down from the switch does not help either. The host's own check is already down by then, so `Bfd::received` says nothing of it.

The same state is reached when the host itself cannot bind its BFD sockets after such a failure. The warning in `fabric/src/link.rs` (line 688) then says that "the session's hold time alone finds the switch gone", but the link carries nothing.

### What I ran, and what not

- A test of the speaker's core. The real BFD state machine comes up and expires, then the session ends, comes up again, and the switch tells the same route. On `main` the link is said to be up, and the host's table has no route. The test also has the switch say admin down after the failure, and nothing comes of it.
- The tests of the fabric crate (`--lib`), with and without the mend.

The host's table in the test is the stand-in that your own tests use. No real switch was run and no BFD packet was sent.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/7f254cf3efc4ce83f4368d382305713fbf7db358/evidence/found/failed-check-stays-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/7f254cf3efc4ce83f4368d382305713fbf7db358/evidence/found/failed-check-stays-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/7f254cf3efc4ce83f4368d382305713fbf7db358/docs/media/found/found-failed-check-stays.png" width="100%" alt="the new test on main fails: the link's session is up and told a way, and the host has no route to it; with the mend it passes">

With the mend, 205 tests of the crate pass, against 204 on `main` without the new one. The same two fail with it and without it, because my container has no IPv6: `a_check_is_heard_only_when_it_came_over_this_link` and `bfd_sends_from_the_first_free_port_of_its_range_from_the_link_s_own`. The tests that make network namespaces skip themselves when run as root, as I ran them, and count as passed.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/7f254cf3efc4ce83f4368d382305713fbf7db358/upstream/0044-A-link-s-failed-check-ends-with-the-session-it-faile.patch), as `git am` takes it. A session that comes up counts its check as passed until BFD says otherwise, as at the start. It is one line in `Rib::session`.

What it leaves: while a switch does run BFD, a new session carries from the moment it is up, before the check is up again, as the first session after a start does today.
