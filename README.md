<p align="center">
  <img src="docs/media/banner.png" alt="Nine Lives. Kill it. It goes on. A running virtax machine that survives kill -9 of its own monitor: 3,000 of 3,000 kills survived, 16.7 ms median standstill, no answer or disk block lost." width="100%">
</p>

<p align="center">
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/prove.yml"><img alt="Proofs on main" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/prove.yml?branch=main&style=for-the-badge&label=proofs&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/check.yml"><img alt="Checks on main" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/check.yml?branch=main&style=for-the-badge&label=checks&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/try.yml"><img alt="./try on an empty server" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/try.yml?style=for-the-badge&label=./try&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/LSUDOKO/nine-lives?style=for-the-badge&color=ff5a36&labelColor=000000"></a>
  <br>
  <a href="evidence/2026-12-27-clock"><img alt="3,000 of 3,000 kills survived" src="https://img.shields.io/badge/kills%20survived-3%2C000%20of%203%2C000-ff5a36?style=for-the-badge&labelColor=000000"></a>
  <a href="#unit-tests"><img alt="237 monitor tests pass" src="https://img.shields.io/badge/monitor%20tests-237%20pass-ffb454?style=for-the-badge&labelColor=000000"></a>
  <a href="https://github.com/boxd-sh/virtax/releases/tag/v0.1.22"><img alt="For virtax 0.1.22" src="https://img.shields.io/badge/virtax-0.1.22-bfad9f?style=for-the-badge&labelColor=000000"></a>
  <a href="https://virtax.dev/hackathon"><img alt="virtax holiday hackathon" src="https://img.shields.io/badge/virtax-holiday%20hackathon-4a150c?style=for-the-badge&labelColor=000000"></a>
  <a href="#licence"><img alt="Licence: PolyForm Noncommercial and Apache-2.0" src="https://img.shields.io/badge/licence-PolyForm%20NC%20%2B%20Apache--2.0-8a766b?style=for-the-badge&labelColor=000000"></a>
</p>

<p align="center">
  <a href="https://nine-lives.adoranto737.workers.dev"><b>Website</b></a> ·
  <a href="https://nine-lives.adoranto737.workers.dev/runs"><b>Replay all 3,000 kills</b></a> ·
  <a href="#try-it"><b>Try it</b></a> ·
  <a href="#for-judges"><b>For judges</b></a> ·
  <a href="#results"><b>Results</b></a> ·
  <a href="#how-it-works"><b>How it works</b></a> ·
  <a href="docs/design.md"><b>Design</b></a> ·
  <a href="evidence"><b>Evidence</b></a>
</p>

[virtax](https://virtax.dev) runs each machine in one process, its monitor, `virtax-vmm`. When that process dies, by a bug, a signal or an update, the machine dies with it.

**With Nine Lives the machine goes on.** Same memory, same boot, same TCP connections, every disk block as it was written. It stands still for some tens of milliseconds, and a new monitor has it. The same way puts a new build of the monitor under running machines, with no draining and no second server.

It is a patch to virtax 0.1.22 of six commits, one tool for the operator, and the proofs on this page.

<p align="center">
  <img src="docs/media/kill.gif" alt="Terminal recording: a client gets thousands of answers over one connection while ninelives kill ends the machine's monitor twice. The machine stands still for 16.1 and 22.7 ms, and the count of answers goes on." width="100%">
  <br><sub><b>A real terminal, in real time.</b> One client, one TCP connection. The monitor is killed twice, the machine stands still for 16.1 ms and 22.7 ms, and the answers go on in order.</sub>
</p>

## Contents

[For judges](#for-judges) · [The problem](#the-problem) · [Results](#results) · [Try it](#try-it) · [Use it](#use-it) · [How it works](#how-it-works) · [Everything that was tested](#everything-that-was-tested) · [What it costs](#what-it-costs) · [Faults found in virtax](#faults-found-in-virtax) · [Runs that failed](#runs-that-failed-and-what-they-mended) · [Limits](#limits) · [Prior work](#prior-work) · [Run the proofs](#run-the-proofs-yourself) · [Repository](#the-repository) · [Releases](#releases) · [Licence](#licence)

## For judges

| Time | Look at | What it shows |
| --- | --- | --- |
| 1 min | [The recording above](docs/media/kill.gif), and [the same kill on stock virtax](#the-problem) | What changes |
| 2 min | [The replay](https://nine-lives.adoranto737.workers.dev/runs) | Every kill of the run and every answer around it, from the committed data |
| 5 min | [docs/design.md](docs/design.md) | The keeper, the journal, and the write in the middle |
| 5 min | [patches/](patches) | Six commits. The first five are under 70 lines each |
| 10 min | [`./try`](#try-it) on an empty server | All of it, on your own hardware |
| Any time | [docs/found.md](docs/found.md) | Three faults of virtax 0.1.22 that the proofs met, with the lines and the runs |

**What it does with virtax.** It changes the monitor itself: 34 files, 3,114 lines added and 93 taken away. The new monitor builds the machine with virtax's own `prepare` and `restore`, the code that moves machines between servers. The worker, the storage server, the control plane and the kernel module are as virtax ships them.

**What was hard.**

- KVM answers only the address space that made a machine, so passing descriptors to another process does not help. The keeper has to share the monitor's memory and still outlive it.
- The monitor can die at any instruction, with any lock held. So nothing on the way back may take a lock or use the C library's allocator.
- A processor may have stopped at a write to a device. Whether the device had it must be known, or the write is lost or made twice.
- The new monitor can be killed too, in the middle of its work or right after it.

**How it was built.** Each claim here has a proof that anyone can run. For each change to the patch CI runs the kills (100 of each kind), the shapes, the renewal, the cost and the unit tests. The runs of 1,000 are started by hand. Runs that failed are [listed](#runs-that-failed-and-what-they-mended) and their data is kept.

## The problem

The same kill on virtax's own monitor. The next answer never comes, and the machine is `stopped`:

<p align="center">
  <img src="docs/media/stock.gif" alt="Terminal recording on stock virtax: kill -9 of the monitor. Answer 1801 never came, timed out. vx machine get says Phase: stopped." width="100%">
</p>

| | virtax 0.1.22 | With Nine Lives |
| --- | --- | --- |
| The monitor crashes or is killed | The machine is gone | The machine stands still for some tens of ms and goes on |
| Memory and running processes | Lost | Kept |
| Open TCP connections | Lost | Kept |
| A new build of the monitor | Move each machine away, or restart it | `ninelives renew`, in place |
| A new build that is broken | | The build before it goes on with the machine, and the update stops there |

## Results

> **Read the times as those of this server.** All runs are on GitHub's runners: KVM is nested and the server is shared. On hardware of your own they will differ.

All of this is from [one run](https://github.com/LSUDOKO/nine-lives/actions/runs/52034982968) of 27 December 2026, with the patches that are released as v0.1.1. Each row is one machine that lived through all of its 1,000 kills.

| What was killed | Survived | Standstill: half within | 99 of 100 within | Longest | Client's wait: half within | 99 of 100 within | Longest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| The monitor | **1,000 of 1,000** | **16.7 ms** | 141.5 ms | 394.5 ms | 37.0 ms | 160.1 ms | 411.0 ms |
| One of four at random: monitor, keeper, the new monitor at its work, or just after | **1,000 of 1,000** | **18.3 ms** | 59.9 ms | 65.4 ms | 55.4 ms | 83.6 ms | 91.4 ms |
| Each new monitor within 3 ms of having the machine | **1,000 of 1,000** | **19.3 ms** | 47.7 ms | 64.6 ms | 63.7 ms | 133.1 ms | 147.9 ms |
| *virtax's own monitor, for comparison* | 0 of 1 | | | | | | |
| *Monitor and keeper in the same instant* | 0 of 1 | | | | | | |

<p align="center">
  <img src="docs/media/chart-kills.png" alt="Three scatter charts of 1,000 kills each. Nearly all standstills lie between 10 and 50 ms. The medians are 16.7, 18.3 and 19.3 ms; the longest are 394.5, 65.4 and 64.6 ms." width="100%">
</p>

What the three machines did meanwhile, and what they lost:

| | Monitor | Mixed | Young | Together |
| --- | ---: | ---: | ---: | ---: |
| Answers over one TCP connection, in order | 109,787 | 265,877 | 232,534 | **608,198** |
| Disk blocks written, read back and compared | 129,484 | 251,487 | 267,590 | **648,561** |
| Steps counted in memory | 17,471,500 | 33,519,000 | 30,874,000 | **81,864,500** |
| Answers lost, repeated or out of order | 0 | 0 | 0 | **0** |
| Blocks that differed | 0 | 0 | 0 | **0** |
| Boots | 1 | 1 | 1 | |
| Descriptors of the monitor after the first kill, and after the last | 78, 78 | 78, 78 | 78, 78 | |

<details>
<summary><b>How to read these times</b></summary>
<br>

- **Standstill** is from the kill to the moment the next monitor has the machine. The keeper notices a kill 0.2 ms after the signal in the median.
- **The client's wait** is for the one answer that the kill held up. It is longer than the standstill: the machine starts in a new KVM machine whose page tables are empty. I expect that to be most of the difference, and have not measured it apart.
- In the second row 224 kills hit the keeper alone. The machine does not stand still for those, and a new keeper is made.
- In the third row two monitors die shortly after one another. The standstill is that of the second death, and the wait is for both.
- **The tail.** In the first row 16 of 1,000 kills took more than 100 ms. In those, `restore` took 186 ms on average instead of 5 ms, and the other stages took no longer than usual. Why, I do not know yet.

</details>

<p align="center">
  <img src="docs/media/proof-kills.png" alt="Console output of prove/kills: 1,000 kills, 1,000 survived, and nine checks that say ok" width="100%">
  <br><sub>What the proof itself printed: <a href="evidence/2026-12-27-clock/console/kills-monitor.txt">whole output</a>, <a href="evidence/2026-12-27-clock/nine-monitor.json">each kill as JSON</a>. The pictures of terminals on this page are drawn from such output and from <a href="evidence/2026-12-27-recorded">recorded sessions</a>.</sub>
</p>

<p align="center">
  <img src="docs/media/film-thousand.gif" alt="From the film: a bar for each of 1,000 kills, and the words 1,000 of 1,000" width="720">
  <br><sub>The same 1,000 kills in the project's film: a bar for each, drawn from the data.</sub>
</p>

## Try it

On an empty Ubuntu 26.04 server with an x86-64 processor, `/dev/kvm`, and `sudo` without a password:

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
./try
```

`try` installs virtax as a cluster of one if it is not there, puts the patched monitor in the place of virtax's own, starts a machine that counts, and kills its monitor three times:

<p align="center">
  <img src="docs/media/proof-try.png" alt="Output of ./try on a clean server: the count goes 1704, 2635, 3560, 4482 through three kills with standstills of 14.6, 13.0 and 12.4 ms, and the boot id stays 0f7327a7" width="100%">
  <br><sub>From <a href="https://github.com/LSUDOKO/nine-lives/actions/runs/52039144102">a clean server with the released build</a>. The boot id stays, and the count goes on.</sub>
</p>

### On a server that runs virtax 0.1.22 already

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
curl -fsSLO https://github.com/LSUDOKO/nine-lives/releases/latest/download/virtax-vmm
sudo ./ninelives install virtax-vmm   # New machines run on it. Those that run now are left alone.
sudo ./ninelives undo                 # Puts virtax's own monitor back.
```

`tools/build` makes the same monitor from virtax's source.

## Use it

`ninelives` is one Python file with nothing to install. It needs root, for the monitors are root's.

| Command | What it does |
| --- | --- |
| `ninelives status` | Every machine on this server, its monitor, keeper and lives |
| `ninelives watch` | The same, as it changes |
| `ninelives history MACHINE` | Each death: when, how long the machine stood still, how many new monitors were tried in vain |
| `ninelives kill MACHINE` | Ends its monitor with SIGKILL, and says what came of it. Refuses if the machine has no keeper |
| `ninelives install FILE` | Puts a patched `virtax-vmm` in the place of the one that is there |
| `ninelives renew [MACHINE...]` | Has machines go on under the build that is installed now, one after the other |
| `ninelives undo` | Puts virtax's own `virtax-vmm` back |

`MACHINE` is an id or the beginning of one. `status` and `history` print JSON with `--json`.

<p align="center">
  <img src="docs/media/status.png" alt="ninelives status: six machines with life, monitor, keeper, last death, how long it stood still, and build" width="100%">
</p>

<p align="center">
  <img src="docs/media/watch.gif" alt="Terminal recording of ninelives watch: the life of one machine goes up as its monitor is killed again and again" width="100%">
  <br><sub><code>ninelives watch</code> while one machine's monitor is killed again and again.</sub>
</p>

### A new build of the monitor, with no draining

<p align="center">
  <img src="docs/media/renew.gif" alt="Terminal recording: ninelives install, then ninelives renew. Five machines go on under the new build after 26.9, 157.6, 56.5, 73.3 and 50.6 ms, while a client keeps getting answers." width="100%">
  <br><sub>Five running machines get a new build. The client's connection to the first of them holds.</sub>
</p>

An update takes the way of a death, so each kill proves it as well. If the new build cannot take a machine on, the machine goes on under the build it had, and `renew` leaves the others alone.

## How it works

<p align="center">
  <img src="docs/media/architecture.png" alt="Diagram. The monitor, the journal and the keeper share one address space. The keeper sleeps on the monitor's pidfd. After a death it reads the journal and KVM, and starts a new monitor, which maps the guest memory by name, is handed the taps and joins the storage server again." width="100%">
</p>

When a monitor dies, most of its machine is still there. Guest memory has a name in virtax's kernel module. Registers stay in KVM as long as somebody has the descriptors open. Disks are served by virtax's storage server, a process of its own. Two things are missing: somebody who has the descriptors, and what the devices were told.

1. **A keeper.** The monitor starts a second process with `clone(CLONE_VM | CLONE_FILES)`. It shares the monitor's memory and descriptors, so KVM still answers it, but a SIGKILL of the monitor does not reach it. It sleeps on the monitor's pidfd and costs one stack.
2. **A journal.** What the devices were told (ring addresses, features, interrupt vectors) is written down before the machine goes on from the write. Each part has two pages, and one store puts a page in use. So a monitor can die at any instruction and the journal is whole.
3. **The write in the middle.** Each page says for which exit of which processor it was written. That settles whether a device had the write a processor stopped at:

   | The processor stopped at | The keeper | So |
   | --- | --- | --- |
   | A write that the journal has | does nothing | it is not made twice |
   | A write that the journal does not have | takes it from the page KVM shares, and the new monitor makes it | it is not lost |
   | A read | drops it, for KVM has not moved past it | the machine reads again |

4. **The hand-over.** The keeper joins registers and journal into the format in which virtax moves machines, and starts a new monitor. That one runs virtax's own `prepare` and `restore`.
5. **One owner.** One compare-and-swap in shared memory says whose the machine is. If a new monitor fails before that, the keeper tries another, for up to 40 seconds.

<p align="center">
  <img src="docs/media/takeover.png" alt="Sequence of a takeover: SIGKILL at 0 ms, state joined at 4.4 ms, devices freed at 4.9 ms, the new process runs at 8.7 ms, prepared at 11.4 ms, the machine runs at 16.8 ms" width="100%">
</p>

<p align="center">
  <img src="docs/media/chart-stages.png" alt="Where 16.8 ms go: reading the machine 4.4 ms, freeing its devices 0.5 ms, starting a process 3.8 ms, prepare 2.7 ms, restore 5.3 ms" width="100%">
  <br><sub>Drawn from <a href="evidence/2026-12-27-clock/stages.json">stages.json</a>, which <a href="docs/media/src/stages.py">stages.py</a> reads from the monitors' own log.</sub>
</p>

<table>
<tr>
<td width="50%"><img src="docs/media/film-keeper.gif" alt="From the film: the keeper, a small lamp, next to the monitor, a large one, with clone(CLONE_VM | CLONE_FILES) above"><br><sub><b>The keeper.</b> A second process in the same memory. From the film.</sub></td>
<td width="50%"><img src="docs/media/film-kill.gif" alt="From the film: the monitor goes out and another comes on, slowed 215 times, standing still for 16.1 ms while its client waited 33.1 ms"><br><sub><b>One kill, slowed 215 times.</b> The times are those of the recording above.</sub></td>
</tr>
</table>

[docs/design.md](docs/design.md) has all of it, and [docs/decisions.md](docs/decisions.md) the ways that were not taken.

## Everything that was tested

| Proof | What it does | Result |
| --- | --- | --- |
| [`prove/kills`](prove/kills) | Kills the monitor, the keeper or the new monitor of a machine that counts, writes its disk and answers | 3,000 of 3,000 survived, 9 checks each |
| [`prove/shapes`](prove/shapes) | Kills after, and in the middle of, what is done to a machine | 15 of 15 |
| [`prove/renew`](prove/renew) | Puts a new build under machines that work, then a broken one | All went on; the broken build was given up at the first |
| [`prove/shrink`](prove/shrink) | Gives a machine processors and takes them back. Kills nothing | Stock: 1 of 16 tries failed. Patched: 0 of 16 |
| [`prove/cost`](prove/cost) | Measures a machine that nobody kills, on both monitors in turns | [Within 1% on average](#what-it-costs) |
| [`prove/probes`](prove/probes) | Asks the kernel alone, with no virtax: does a KVM machine outlive a kill of any of its holders? | Passes |
| [`./try`](try) | The whole way on an empty server | Passes on the released build |
| [Unit tests](#unit-tests) | The monitor, the tool, the website | 237, 8 and 37 pass |

### Fifteen shapes of a machine

A machine is not always running quietly when its monitor dies. Each of these is a kill at a harder moment:

<p align="center">
  <img src="docs/media/proof-shapes.png" alt="Console output of prove/shapes: fifteen lines that say ok" width="100%">
</p>

<details>
<summary><b>The fifteen as a table</b></summary>
<br>

| # | The monitor is killed | Result |
| ---: | --- | --- |
| 1 | As the machine was made | ok |
| 2 | While it is paused: it stays paused, and goes on when it is resumed | ok |
| 3 | After it was given processors | ok |
| 4 | After a processor was taken away | ok |
| 5 | After it was given memory | ok |
| 6 | After it was given a disk | ok |
| 7 | After the disk was taken away | ok |
| 8 | After it was given a net | ok |
| 9 | Eight times while processors came and went | ok |
| 10 | Eight times while a disk came and went | ok |
| 11 | While the storage server was started again | ok |
| 12 | And then a point is captured of it | ok |
| 13 | Then it is hibernated and woken, and killed again | ok |
| 14 | Then it restarts by itself, and is killed again | ok |
| 15 | Five times as it switched itself off: it is off, and not left running with nothing in it | ok |

[Output](evidence/2026-12-27-clock/console/shapes.txt) · [JSON](evidence/2026-12-27-clock/shapes.json)

</details>

### A new build, and a broken one

Six machines at work went on under a new build after 49.2, 54.3, 60.4, 67.1, 70.0 and 109.5 ms. None was started again, and none lost a block of its disk. Then a build that cannot run was installed. The first machine went on under the build before it, and the others were left alone.

<details>
<summary><b>The whole output</b></summary>
<br>
<p align="center">
  <img src="docs/media/proof-renew.png" alt="Console output of prove/renew: seven machines renewed, then a broken build is given up at the first machine, and four checks say ok" width="100%">
  <br><sub>The seventh machine, renewed after 76.1 ms, is the client that asks. <a href="evidence/2026-12-27-clock/console/renew.txt">Text</a> · <a href="evidence/2026-12-27-clock/renew.json">JSON</a></sub>
</p>
</details>

### Six Intel hosts

Intel hosts under Hyper-V showed a fault that others did not, so 900 more kills went to six of them, each within 3 ms of the new monitor's having the machine. All 900 were survived.

| Host | Kills survived | Half within | 99 of 100 within | Longest |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 150 of 150 | 12.5 ms | 27.2 ms | 41.8 ms |
| 2 | 150 of 150 | 16.9 ms | 44.1 ms | 44.2 ms |
| 3 | 150 of 150 | 13.7 ms | 43.0 ms | 47.7 ms |
| 4 | 150 of 150 | 14.1 ms | 39.4 ms | 42.3 ms |
| 5 | 150 of 150 | 10.7 ms | 17.7 ms | 19.0 ms |
| 6 | 150 of 150 | 15.4 ms | 37.1 ms | 43.6 ms |

<sub>Do not compare these times with those above. This run is older and counted from when the kernel said that the monitor was gone, some 4 ms after the kill. <a href="evidence/2026-12-27-young">Data</a>.</sub>

### Unit tests

| What | Tests | Run by |
| --- | --- | --- |
| The patched monitor | 237 pass in CI. 65 more need `/dev/kvm` and are left out there, as virtax marks them. The patches add 15: 14 run in CI, and one, for the masked interrupt, is run by hand | `tools/build test` |
| `ninelives`, the tool | 8 pass | `python3 tests/test_ninelives.py` |
| The website and its data | 37 pass | `cd site && bun run check` |

<details>
<summary><b>The 15 tests of the patches, as CI printed them</b></summary>
<br>
<p align="center">
  <img src="docs/media/proof-tests.png" alt="Console output of the unit tests of the patches: 14 ok and one ignored, for it needs /dev/kvm. In all 237 passed, 0 failed, 65 ignored" width="100%">
  <br><sub><a href="evidence/2026-12-27-clock/console/unit-tests.txt">All 302 tests</a></sub>
</p>
</details>

## What it costs

A machine that nobody kills pays 0.2 MiB more memory for its monitor, in every run (169 to 277 KiB). For the rest no cost shows:

<p align="center">
  <img src="docs/media/chart-cost.png" alt="The patched monitor against stock over 18 runs. Mean differences: disk reads 0.0%, synced writes -0.5%, network round trips -0.6%, compute -0.5%, time until ready +0.8%. Single runs spread from -18% to +23%." width="100%">
</p>

| Over 18 runs | Mean difference | Lowest | Highest |
| --- | ---: | ---: | ---: |
| Disk reads per second | 0.0% | −5.3% | +5.0% |
| Synced disk writes per second | −0.5% | −15.0% | +11.9% |
| Network round trips per second | −0.6% | −11.3% | +22.6% |
| Compute | −0.5% | −8.8% | +8.1% |
| Time until ready | +0.8% | −17.9% | +22.5% |

Single runs on a shared server differ by far more than these means, so a cost of a few percent could hide there. The 18 runs are of successive builds of the patches. Every run is in [evidence/all-runs](evidence/all-runs).

## Faults found in virtax

The proofs met three faults that are in virtax 0.1.22 itself. [docs/found.md](docs/found.md) has the lines of code and the runs.

| Fault | When it shows | What was done |
| --- | --- | --- |
| **An interrupt raised by an eventfd while its vector is masked is lost.** The device can then stay silent | When a guest moves interrupts, as it does when a processor is taken away. It needs no death | Patch [0004](patches/0004-Raise-an-interrupt-that-came-while-its-vector-was-ma.patch), with a unit test that fails without it. It needs `/dev/kvm`, so it is run by hand and not in CI |
| **An NMI that KVM says as an exception cannot be set again**: `EINVAL` | On Intel under Hyper-V, when a processor's state is read at an NMI that was cut short | Patch [0005](patches/0005-Take-back-an-NMI-that-KVM-says-as-an-exception.patch), with a unit test |
| **A dead monitor's storage session can delete the socket of the next one** | When a machine starts again within milliseconds of its monitor's death | A new monitor waits until the old socket is gone. The mend in the storage server is written down |

For the first one, `prove/shrink` resized machines and killed nothing. With virtax's own monitor one machine of 16 gave no answer for 15 seconds in its 24th round, which fits the fault. With the patch it was none of 16. One against none is too few to prove it, so the unit test shows it directly.

## Runs that failed, and what they mended

The committed runs hold 9,247 kills on the patched monitor, from the first build to the last. One machine was lost, and one miscounted its lives. Both faults are mended, and the last full run is the one above.

| Run | What went wrong | What changed |
| --- | --- | --- |
| [second](evidence/2026-12-27-second) | Each life left 38 descriptors to the next. Only half of the standstills were within 66.9 ms | Descriptors are closed, and assets are no longer hashed while the machine stands still |
| [third](evidence/2026-12-27-third) | 3 of 100 kills took five seconds | The race over the storage socket is waited out |
| [fifth](evidence/2026-12-27-fifth) | **A machine was lost at kill 43 of the mixed run** | The NMI that KVM would not take back is mended |
| [sixth](evidence/2026-12-27-sixth) | Two shapes failed: a device fell silent | The interrupt lost while masked is mended |
| [thousand](evidence/2026-12-27-thousand) | All 3,000 survived, but the client had stopped asking before the last 136 kills | The client now asks until the last kill is over |
| [forgot](evidence/2026-12-27-forgot) | The count of lives fell by 64 at kill 604. The machine itself lived on | The list of deaths is handed over before the machine is |
| [clock](evidence/2026-12-27-clock) | Nothing | The results on this page |

[evidence/README.md](evidence/README.md) tells of all of them.

## Limits

What ends a machine still:

- **Monitor and keeper killed in the same instant.** `prove/kills --target both` shows it.
- **The kernel's out-of-memory killer**, which kills all that share a memory.
- **The host's kernel.** A server that crashes takes its machines with it.
- **Nine monitors in a row that live less than 250 ms each.** Then the machine itself is what kills them.
- **A death while the machine is being made or restarts itself.** It does not run at that moment.

What a machine loses at a death: open `vx machine exec` streams, for they go over vsock, and console output that was not passed on yet. An order that was under way, such as a resize, may have to be given again.

A guest that can crash its monitor gets a new one each time, so it may try more often than on stock virtax. Only x86-64 is supported, and only virtax 0.1.22.

## Prior work

Changing the monitor under a running machine is not new. [Orthus](https://doi.org/10.1145/3297858.3304034) (ASPLOS 2019) and [QEMU's checkpoint and restart](https://www.qemu.org/docs/master/devel/migration/CPR.html) do it when the old monitor takes part, and [Cloud Hypervisor](https://github.com/cloud-hypervisor/cloud-hypervisor/blob/main/docs/live_migration.md) can move a machine to another process on the same host. They need the old process to be well and to hand its state over. ReHype brought a crashed Xen hypervisor back under its machines.

New here, as far as I could find: the monitor may die without warning at any instruction, and an ordinary process next to it, with no change to the kernel, brings the same machine back.

virtax did the larger part of the work. Its storage server is a process of its own, guest memory has a name in the kernel, and machines can be moved in a versioned format. Nine Lives stands on all three.

## Run the proofs yourself

On GitHub, fork this repository and start the [prove workflow](.github/workflows/prove.yml). It takes the number of kills. On a server:

```sh
tools/one-server                      # A cluster of one.
. ~/virtax/env
tools/build                           # out/virtax-vmm from virtax's source and the patches.
sudo ./ninelives install out/virtax-vmm
sudo -E env "PATH=$PATH" python3 prove/kills --kills 1000 --target mixed
sudo -E env "PATH=$PATH" python3 prove/shapes
sudo -E env "PATH=$PATH" python3 prove/cost out/virtax-vmm
```

`--target` takes `monitor`, `keeper`, `heir` (the new monitor at its work), `young` (within 3 ms of having the machine), `mixed` (one of those four each time) and `both`. Each proof exits with 1 if a machine lost anything.

## The website

[nine-lives.adoranto737.workers.dev](https://nine-lives.adoranto737.workers.dev) shows one kill step by step in 3D, and replays the real runs next to a stock machine.

<table>
<tr>
<td width="50%"><a href="https://nine-lives.adoranto737.workers.dev"><img src="docs/media/site-home.jpg" alt="Home page: Kill it. It goes on. A glowing machine among glass lamps"></a><br><sub><b>Home.</b> The button kills the monitor.</sub></td>
<td width="50%"><a href="https://nine-lives.adoranto737.workers.dev"><img src="docs/media/site-step.jpg" alt="Home page, one step of the kill: it reads the processors"></a><br><sub><b>One kill, step by step.</b></sub></td>
</tr>
<tr>
<td width="50%"><a href="https://nine-lives.adoranto737.workers.dev/runs"><img src="docs/media/site-runs.jpg" alt="The replay: the stock machine is lost at 1.2 s, the other is running and was killed 13 times"></a><br><sub><b>Watch it die.</b> Stock is lost at 1.2 s; the other was killed 13 times by then and answers.</sub></td>
<td width="50%"><a href="https://nine-lives.adoranto737.workers.dev/how"><img src="docs/media/site-how.jpg" alt="How it works: what is left after kill -9. Only the monitor is gone"></a><br><sub><b>What is left after <code>kill -9</code>.</b></sub></td>
</tr>
</table>

## The repository

| Path | What is there |
| --- | --- |
| [`patches/`](patches) | The change to virtax, as six commits |
| [`ninelives`](ninelives) | The operator's tool |
| [`try`](try) | The whole thing on an empty server |
| [`tools/`](tools) | Builds the monitor from virtax's source; installs virtax on one server |
| [`prove/`](prove) | The proofs |
| [`evidence/`](evidence) | What they showed: JSON, console output, recordings |
| [`docs/`](docs) | [Design](docs/design.md), [decisions](docs/decisions.md), [faults found](docs/found.md), and the pictures of this page with [the script that draws them](docs/media/src/make.py) |
| [`site/`](site), [`brand/`](brand) | The website, and the marks |

<details>
<summary><b>The six commits</b></summary>
<br>

| Patch | Lines | What it does |
| --- | ---: | --- |
| [0001](patches/0001-Serve-on-a-listener-that-listens-already.patch) | +25 −1 | Serves on a listener that listens already, so the worker's socket outlives a monitor |
| [0002](patches/0002-Say-a-machine-s-fittings-as-they-are-ordered.patch) | +56 | Says a machine's fittings as they were ordered |
| [0003](patches/0003-Read-a-processor-s-state-without-a-word-of-it.patch) | +25 −9 | Reads a processor's state without logging, so the keeper may do it |
| [0004](patches/0004-Raise-an-interrupt-that-came-while-its-vector-was-ma.patch) | +38 | Raises an interrupt that came while its vector was masked |
| [0005](patches/0005-Take-back-an-NMI-that-KVM-says-as-an-exception.patch) | +56 −10 | Takes back an NMI that KVM says as an exception |
| [0006](patches/0006-A-machine-outlives-its-monitor.patch) | +2,914 −73 | The keeper, the journal and the takeover |

</details>

## Releases

| Release | What is in it |
| --- | --- |
| [**v0.1.1**](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.1.1), the latest | The patches that the 3,000 kills, the shapes and the renewal above were run with. The list of deaths is safe from a kill right after the takeover, and the standstill is counted from the kill |
| [v0.1.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.1.0) | The first one |

Each has `virtax-vmm` for x86-64 Linux, the tool, `SHA256SUMS` and the licences. CI builds them from the tag.

## Licence

The patches are under virtax's own licences: PolyForm Noncommercial 1.0.0 with the Virtax Small Company Exception, and Apache-2.0 for the part that virtax has under it. [NOTICE.md](NOTICE.md) says which is which.

Nine Lives was made for the [virtax holiday hackathon](https://virtax.dev/hackathon), from 27 December 2026 on. It is not part of virtax and not made by boxd.
