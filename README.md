<p align="center"><img src="brand/lockup.svg" alt="Nine Lives" width="360"></p>

A running [virtax](https://virtax.dev) machine that survives `kill -9` of its own monitor, and moves to a new build of that monitor while it runs.

virtax runs each machine in one process, `virtax-vmm`. If that process dies, by a bug, a signal or an update, the machine dies with it. With Nine Lives the machine goes on: same memory, same boot, same TCP connections, every block of its disk as written. It stands still for some tens of milliseconds in between.

**[nine-lives.adoranto737.workers.dev](https://nine-lives.adoranto737.workers.dev)** shows how it works, and [replays all 3,000 kills](https://nine-lives.adoranto737.workers.dev/runs) that were measured.

It is a patch to virtax v0.1.22 of six commits, a tool for the operator, and the proofs below. It was made from nothing for the virtax holiday hackathon, from 27 December 2026 on.

## Try it

On an empty Ubuntu 26.04 server (x86-64, `/dev/kvm`, `sudo` without a password):

```
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
./try
```

`try` installs virtax as a cluster of one if it is not there, puts the patched monitor in the place of virtax's own, starts a machine that counts, kills its monitor three times, and shows the count go on.

On a server that runs virtax 0.1.22 already, fetch `virtax-vmm` from the [latest release](https://github.com/LSUDOKO/nine-lives/releases/latest) or build it with `tools/build`, and:

```
sudo ./ninelives install virtax-vmm   # New machines run on it. Those that run now are left alone.
sudo ./ninelives undo                 # virtax's own monitor is back in its place.
```

## Use it

| Command | What it does |
| --- | --- |
| `ninelives status` | Every machine on this server, its monitor, keeper and lives |
| `ninelives watch` | The same, as it changes |
| `ninelives history MACHINE` | Each death: when, and how long the machine stood still |
| `ninelives kill MACHINE` | Ends its monitor with SIGKILL, and says what came of it |
| `ninelives install FILE` | Puts a patched `virtax-vmm` in the place of the one that is there |
| `ninelives renew [MACHINE...]` | Has machines go on under the build that is installed now, one after the other |
| `ninelives undo` | Puts virtax's own `virtax-vmm` back |

If a new build cannot take a machine on, the machine goes on under the build it had, and `renew` stops there.

## How it works

1. **A keeper.** The monitor starts a second process with `clone(CLONE_VM | CLONE_FILES)`. It shares the monitor's memory and descriptors, so KVM still answers it, but a SIGKILL of the monitor does not reach it. It sleeps on the monitor's pidfd.
2. **A journal.** What the devices were told (rings, features, interrupt vectors) is written down before the machine goes on from the write. One store puts a page in use, so a monitor can die at any instruction.
3. **The write in the middle.** Each page says for which exit of which processor it was written. So the keeper knows whether a device had the write a processor stopped at, and it is made exactly once.
4. **The hand-over.** The keeper reads the processors from KVM, joins them with the journal in virtax's own format for moving machines, and starts a new monitor. That one builds the machine by virtax's own `prepare` and `restore`.
5. **One owner.** One compare-and-swap in shared memory says whose the machine is. If a new monitor fails before that, the keeper tries another.

[docs/design.md](docs/design.md) has all of it, and [docs/decisions.md](docs/decisions.md) the ways that were not taken.

## What was measured

On 27 December 2026, in [one run](https://github.com/LSUDOKO/nine-lives/actions/runs/52034982968) on three GitHub runners:

| Killed | Kills | Survived | Half stood still for at most | 99 of 100 | Longest | Half of the clients' waits | Longest |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The monitor | 1,000 | 1,000 | 16.7 ms | 141.5 ms | 394.5 ms | 37.0 ms | 411.0 ms |
| One of these each time: the monitor, its keeper, or the monitor and then the new one, at its work or just after | 1,000 | 1,000 | 18.3 ms | 59.9 ms | 65.4 ms | 55.4 ms | 91.4 ms |
| Each new monitor, within 3 ms of having the machine | 1,000 | 1,000 | 19.3 ms | 47.7 ms | 64.6 ms | 63.7 ms | 147.9 ms |
| virtax's own monitor | 1 | 0 | | | | | |
| Monitor and keeper at once | 1 | 0 | | | | | |

Each row is one machine. Through its 1,000 kills it kept one boot and one TCP connection. The three together answered 608,198 questions in order, and read back 648,561 disk blocks with none wrong. The last monitor held as many descriptors as the first.

The standstill is counted from the kill to the moment the next monitor has the machine. A client waits longer for the answer that the kill held up, so its wait is in the table too. In the third row two monitors die each time, shortly after one another: the standstill is that of the second death, and the wait is for both.

What it costs a machine that nobody kills: 0.2 MiB more memory for its monitor, in every run. For the rest, no cost shows. Over all 18 runs of `prove/cost`, disk reads, synced disk writes, network round trips and compute are on average within 1% of those on virtax's own monitor. Single runs differ by far more, to either side: synced writes were lower in 10 runs and higher in 8, from 15% less to 12% more. So a cost of a few percent could hide there. Every run is in [evidence/all-runs](evidence/all-runs).

Each run is on a GitHub runner, so KVM is nested and the server is shared. Read the times as those of such a server and not of yours. The results are in [evidence/](evidence), with the ones that found faults. Anyone can run them again: the [prove workflow](.github/workflows/prove.yml) takes the number of kills.

| Proof | What it does |
| --- | --- |
| `prove/kills` | Kills the monitor of a machine that counts, writes its disk and answers over one TCP connection. `--target` also takes `keeper`, `heir` (the new monitor in the middle of its work), `young` (the new monitor within 3 ms of having the machine), `mixed` and `both`. |
| `prove/shapes` | Kills the monitor after, and in the middle of, what is done to a machine: a pause, a resize, a plug, a hibernation, a restart of the storage server, a power-off |
| `prove/renew` | Replaces the build of the monitor under machines that work, and then tries one that is broken |
| `prove/shrink` | Gives a machine that works processors and takes them back, and kills nothing. It goes with a fault of virtax that the patch mends, which a unit test shows directly: with virtax's own monitor one try of 16 failed, with the patch none of 16 |
| `prove/cost` | Measures a machine that nobody kills on both monitors, in turns |

## What ends a machine still

- Its monitor and its keeper killed in the same instant. `prove/kills --target both` shows it.
- The kernel's out-of-memory killer, which kills all that share a memory.
- The host's kernel.
- Nine monitors in a row that live less than 250 ms each: then the machine itself is what kills them.

Open `vx machine exec` streams end with a monitor, for they go over vsock, and console output that it had not passed on is lost. An order that was under way, such as a resize or a throttle, may have to be given again. Only x86-64 is supported.

## What is new, and what was there

Updating a monitor under a machine is not new. Orthus (ASPLOS 2019) and QEMU's live update do it when the old monitor takes part, and Cloud Hypervisor can move a machine to another process on the same host. They need the old process to be well and to hand its state over. ReHype brought a crashed Xen hypervisor back under its machines.

New here, as far as I could find: the monitor may die without warning at any instruction, and an ordinary process next to it, with no change to the kernel, brings the same machine back.

virtax itself did the larger part of the work. Its storage server is a process of its own, guest memory has a name in the kernel, and machines can be moved in a versioned format. Nine Lives stands on all three.

## The repository

| Path | What is there |
| --- | --- |
| `patches/` | The change to virtax, as six commits. The fourth and fifth mend faults of virtax that have nothing to do with a death; see [docs/found.md](docs/found.md) |
| `ninelives` | The operator's tool. Python, with nothing to install |
| `tools/` | Builds the monitor from virtax's source; installs virtax on one server |
| `prove/`, `evidence/` | The proofs, and what they showed |
| `site/`, `brand/` | The website, and the marks |

`tools/build test` builds the monitor and runs virtax's own tests of it with those of the patch. `python3 tests/test_ninelives.py` tests the tool.

## Licence

The patches are under virtax's own licences: PolyForm Noncommercial 1.0.0 with the Virtax Small Company Exception, and Apache-2.0 for the part that virtax has under it. [NOTICE.md](NOTICE.md) says which is which.
