# A host service's helper processes outlive it: every restart of the service leaves one more set running on the worker

**virtax 0.1.29**, and `main` at ffa62d95, where I ran the tests. The lines are of `main`. 0.1.24 to 0.1.28 have the same code, by reading.

### What happens

A host service's program may start processes of its own: a shell entrypoint with a helper in the background, or a server with workers. The worker looks only at the program itself.

- When the program ends and a helper does not, the worker starts the service again beside the helper. Nothing ends the helper. A service that keeps ending leaves one more behind each time: in the test, three starts left three.
- When the service is taken out of the configuration, its whole group is asked to end. If the program ends and a helper does not, the helper is never killed. In the test it still ran 20 s later.

By reading, a helper that holds the service's address and port keeps the next copy from listening there, and with its pid file gone no later start of the worker finds it.

I expected what the doc of `end` says: "its group is asked to end, given PATIENCE, and killed if it is still there".

### Why

In `worker/bin/src/services/host.rs` each copy gets a process group of its own. But:

- when a copy is seen to end, `run` removes its pid file (line 692) and starts the next one, and nothing is sent to the group;
- `end` (line 357) sends SIGTERM to the group, then waits for the program alone (`alive`). Once the program is gone it is done, and the SIGKILL after the patience is never sent.

systemd does not clean up either, as the worker's unit has `KillMode=process`.

### What I ran, and what not

Two new tests beside yours in `services/host/tests.rs`, with your shell script as the service and a helper it starts: one service that ends again and again, and one that is no longer listed and whose helper ignores SIGTERM.

I did not run a cluster, and did not try the case of the taken port.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/49977270f7d87c1b390fdf3cd0926cf82f17ec9f/evidence/found/host-helpers-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/49977270f7d87c1b390fdf3cd0926cf82f17ec9f/evidence/found/host-helpers-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/49977270f7d87c1b390fdf3cd0926cf82f17ec9f/docs/media/found/found-host-helpers.png" width="100%" alt="on main three starts of a service leave three helpers running, and a helper of a removed service runs on; with the mend both tests pass">

With the mend, the worker's 33 tests of host services that need no root pass. Of the 25 that need root, 22 pass. Two fail here with and without the mend, because of this container's limits (`…locks_at_most_8_mib…` and `…runs_as_its_own_user…`), and I stopped `…a_tree_of_any_depth…` after more than six minutes, with and without the mend.

### A mend that works here

[The patch, with the tests](https://github.com/LSUDOKO/nine-lives/blob/49977270f7d87c1b390fdf3cd0926cf82f17ec9f/upstream/0060-What-a-host-service-started-is-ended-with-it.patch), as `git am` takes it. `end` waits for the whole group and kills what is left of it after the patience, and `run` calls it for a copy that ended, before the next one starts.

What it leaves: a service whose program ends while the worker itself is down. The worker does not end its helpers when it starts again. A process that leaves the group (`setsid`) is not ended either.
