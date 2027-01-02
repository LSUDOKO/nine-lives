> Detailed record of earlier runs, releases and experiments. See [current changes](README.md) for the opt-in watchdog.

<p align="center">
  <img src="docs/media/banner.png" alt="Nine Lives. Kill it. It goes on. Crash, kill or upgrade its monitor: the virtax machine keeps running. 9,100 of 9,100 deaths survived in public CI, 15,915 of 15,915 on a real server, 501 machines killed at once and all back, 16.7 ms median standstill." width="100%">
</p>

<p align="center">
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/prove.yml"><img alt="Proofs on main" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/prove.yml?branch=main&style=for-the-badge&label=proofs&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/check.yml"><img alt="Checks on main" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/check.yml?branch=main&style=for-the-badge&label=checks&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/try.yml"><img alt="./try on an empty server" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/try.yml?style=for-the-badge&label=./try&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/LSUDOKO/nine-lives?style=for-the-badge&color=ff5a36&labelColor=000000"></a>
  <br>
  <a href="evidence/2027-01-01-thousand-0.1.30"><img alt="9,100 of 9,100 deaths survived" src="https://img.shields.io/badge/deaths%20survived-9%2C100%20of%209%2C100-ff5a36?style=for-the-badge&labelColor=000000"></a>
  <a href="#on-a-real-server"><img alt="Proved on a real server: 15,915 deaths" src="https://img.shields.io/badge/real%20server-15%2C915%20deaths%20survived-ff5a36?style=for-the-badge&labelColor=000000"></a>
  <a href="#unit-tests"><img alt="333 monitor tests pass" src="https://img.shields.io/badge/monitor%20tests-333%20pass-ffb454?style=for-the-badge&labelColor=000000"></a>
  <a href="https://github.com/boxd-sh/virtax/releases/tag/v0.1.30"><img alt="Source for virtax 0.1.30" src="https://img.shields.io/badge/virtax-0.1.30-bfad9f?style=for-the-badge&labelColor=000000"></a>
  <a href="https://virtax.dev/hackathon"><img alt="virtax holiday hackathon" src="https://img.shields.io/badge/virtax-holiday%20hackathon-4a150c?style=for-the-badge&labelColor=000000"></a>
  <a href="#licence"><img alt="Licence: PolyForm Noncommercial and Apache-2.0" src="https://img.shields.io/badge/licence-PolyForm%20NC%20%2B%20Apache--2.0-8a766b?style=for-the-badge&labelColor=000000"></a>
</p>

<p align="center">
  <a href="https://nine-lives.adoranto737.workers.dev"><b>Website</b></a> ·
  <a href="https://nine-lives.adoranto737.workers.dev/runs"><b>Replay all 9,100 deaths</b></a> ·
  <a href="docs/media/demo.mp4"><b>Watch the demo (1m 53s)</b></a> ·
  <a href="#try-it"><b>Try it</b></a> ·
  <a href="#for-judges"><b>For judges</b></a> ·
  <a href="#results"><b>Results</b></a> ·
  <a href="#how-it-works"><b>How it works</b></a> ·
  <a href="docs/design.md"><b>Design</b></a> ·
  <a href="docs/paper/nine-lives.pdf"><b>Paper (v0.3.0)</b></a> ·
  <a href="docs/paper/nine-lives-deck.pdf"><b>Deck</b></a> ·
  <a href="evidence"><b>Evidence</b></a> ·
  <a href="https://github.com/LSUDOKO/virtax/compare/v0.1.30...nine-lives"><b>The change, as a fork of virtax</b></a>
</p>

**Crash, kill or upgrade the process that runs a virtual machine, and the machine keeps running: same memory, same boot, same disks, same open TCP connections.** It goes on even when every process that virtax runs on the server dies at once: the worker, the storage server, the control node, the ingress, and each machine's monitor and keeper.

That was done with 501 machines on [a real server](#on-a-real-server), three times: all 501 ran again within 1.2 s each time. In CI, where it is two machines, they ran again after 16.9 to 37.1 ms in each of ten rounds, with 96,489 answers in order, none lost, and 18,363 disk writes read back right.

**With a second server that stands by, it goes on after its whole server is lost.** On AWS 17 of 17 turns in a row were survived: its server reset, panicked or cut from the network 11 times, the server that stood by reset twice, and virtax's own processes killed 4 times. All 127,677 answers came in order, none wrong, and every one of them was on the disk. At last its server was terminated for good: the client waited 4.0 s and went on over the same connection. This is [in the release since v0.5.0](#when-the-whole-server-is-lost), asked for machine by machine, and has a price.

Nine Lives is a change to virtax's own monitor, the process that a virtual machine lives in, and since v0.5.0 to its worker and storage server: twenty-two patches for virtax 0.1.30 ([read the first twelve in a fork of virtax](https://github.com/LSUDOKO/virtax/compare/v0.1.30...nine-lives)) and a small kernel module. On stock virtax a machine dies with its monitor. Here somebody always keeps what KVM needs to go on, and a new monitor takes the machine up where it stood, on the same server, tens of milliseconds later.

<p align="center">
  <img src="docs/media/all.gif" alt="Terminal recording. A list of every virtax process on the server. Then one line kills them all by their control groups. The machine is in life 7 and had stood still for 28.8 ms. The client's count of answers goes on over the same connection, and uptime says that the machine has been up for 2 minutes." width="100%">
  <br><sub><b>A real terminal, in real time.</b> One line ends every process of virtax: the worker, the storage server, the control node, the ingress, two monitors and two keepers. The machine stood still for 28.8 ms and its connection went on.</sub>
</p>

| What is killed under a machine at work | The machine went on | It stood still: half within | 99 of 100 within |
| --- | ---: | ---: | ---: |
| *Its monitor, on stock virtax* | *0 of 1* | | |
| The monitor, with `kill -9` | **1,000 of 1,000** | 16.7 ms | 26.8 ms |
| The monitor, by a crash | **1,000 of 1,000** | 17.0 ms | 45.0 ms |
| Each new monitor, within 3 ms of having the machine | **1,000 of 1,000** | 16.2 ms | 90.3 ms |
| One at random: monitor, keeper, the new monitor at its work, or just after | **1,000 of 1,000** | 18.7 ms | 56.0 ms |
| Monitor and keeper together, by the kernel ¹ | **1,000 of 1,000** | 13.3 ms | 47.7 ms |
| Both by the out-of-memory killer ¹ | **40 of 40** | 25.5 ms | 64.9 ms at most |
| Every process of virtax on the server ¹ | **10 of 10 rounds**, both machines | 23.2 ms | 37.1 ms at most |

Each row is one machine that died that many times in a row: 1,000 of 1,000 is a thousand deaths. (`kill -9` is the Linux command that ends a process at once. Its 9 is the number of the signal, not of the kills.)

¹ With [the kernel module](#when-nobody-is-left) loaded. [Every row, with its data](#results). These are of GitHub's runners, where KVM is nested. Those of [a real server](#on-a-real-server), with no hypervisor under it, have a section of their own.

**With a database on it.** Three client sessions of PostgreSQL 17 each held a transaction open while the monitor under the database was upgraded from v0.3.0 to v0.4.0, then killed together with its keeper, then given a build that kills itself, then rolled back, then upgraded again. No session broke, all 15 transactions committed, and the longest pause was 16.5 ms. [More on it](#a-database-and-open-sessions).

**What it is for.** A fix of the monitor goes under running machines with `ninelives renew`, without moving or restarting one, and if the new build does not work the one before goes on. A bug in the monitor, an operator's `kill`, a restart of virtax or a server short of memory no longer end the machines on it.

**What it needs.** As it is released, one server. No second server, no copy of a machine's memory that is sent anywhere, and no answer held back until such a copy is safe. So while nothing dies a machine pays 0.2 MiB of memory, and its disk, its net and its processors are as fast as on stock virtax, as far as ten runs can tell. A new machine is ready some 0.1 s later. [Measurements](#what-it-costs).

**What it goes on from.** Not only from quiet work. The first five rows are [fifteen kills at harder moments](#fifteen-shapes-of-a-machine): 15 of 15 in CI, and [15 of 15 on a real server](evidence/2027-01-01-real-server/console/shapes.txt). The others have proofs of their own.

| What virtax does with a machine | When its monitor is killed |
| --- | --- |
| Pause and resume | It stays paused, and goes on when it is resumed |
| Give it processors, memory, a disk, a net; take processors and disks away | It has what it is to have. Also with eight kills in the middle while processors come and go, and eight while a disk does |
| Capture a point, hibernate, wake | All three work after a death, and the woken machine outlives the next one |
| Restart, and switch off | It outlives the next kill after a restart. A machine that was switching itself off is off, not left running |
| Start the storage server again | It goes on, and its disk with it |
| Lose the storage server in the same instant | [60 of 60](#with-the-storage-server-gone-as-well), no block lost |
| Run a command | With [`tools/exec`](#a-command-that-goes-on) the command and every byte of its input and output |
| Move to a new build of the monitor | `ninelives renew`, in place. [A broken build](#a-new-build-and-a-broken-one) is given up at the first machine |

**What still ends a machine.** The host's own kernel or its hardware, unless [a second server stands by](#when-the-whole-server-is-lost), which has a price and is not part of what is installed. And, on a server that cannot load the module, monitor and keeper killed in the same instant.

**What it does for virtax.** Making and proving this found faults in virtax itself. 63 are reported, each with a test that fails; virtax has closed 56 of them as done. [The list](#faults-found-in-virtax).

## Contents

[For judges](#for-judges) · [The problem](#the-problem) · [Results](#results) · [On a real server](#on-a-real-server) · [When the whole server is lost](#when-the-whole-server-is-lost) · [Beyond one server: experiments](#beyond-one-server-experiments) · [Try it](#try-it) · [Use it](#use-it) · [A command that goes on](#a-command-that-goes-on) · [How it works](#how-it-works) · [When the monitor crashes](#when-the-monitor-crashes) · [Everything that was tested](#everything-that-was-tested) · [What it costs](#what-it-costs) · [Faults found in virtax](#faults-found-in-virtax) · [Runs that failed](#runs-that-failed-and-what-they-mended) · [Limits](#operating-conditions) · [Operating it](docs/operate.md) · [Experiments](docs/experiments.md) · [Prior work](#prior-work) · [Paper and deck](#the-paper-and-the-deck) · [Run the proofs](#run-the-proofs-yourself) · [Repository](#the-repository) · [Releases](#releases) · [Licence](#licence)

## For judges

The hackathon asks [what was built on virtax and how it works under the hood](https://virtax.dev/hackathon), and gives its prizes to the engineering. Each line here ends in something that can be run or read.

| Asked | Answer | Proof |
| --- | --- | --- |
| **What was built on virtax** | Crash recovery and live upgrade for virtax's VMM (the monitor of a KVM virtual machine), and high availability across two servers. It changes virtax itself and uses its own `prepare` and `restore`, layered disks and cluster log | [Twelve commits for one server](https://github.com/LSUDOKO/virtax/compare/v0.1.30...nine-lives), [six for two servers](https://github.com/LSUDOKO/virtax/compare/nine-lives...nine-lives-twin), [63 faults reported to virtax](#faults-found-in-virtax) |
| **How it works under the hood** | A keeper that shares the monitor's memory (`CLONE_VM`), a write-ahead journal of virtio device state with exactly-once writes, a Linux kernel module that makes a process in a dead one's memory, and output held until a second server has the state | [docs/design.md](docs/design.md), [`kernel/ninelives.c`](kernel/ninelives.c), [docs/lost-server.md](docs/lost-server.md) |
| **Whether it holds** | 9,100 of 9,100 deaths in public CI, 15,915 of 15,915 on bare metal, 17 of 17 turns with a second server (11 of them the loss of the machine's own server), 26 places of death between two stores, and the runs that failed | [CI run](https://github.com/LSUDOKO/nine-lives/actions/runs/53139622918), [bare metal](#on-a-real-server), [lost servers](evidence/2027-01-02-lost-server), [failed runs](#runs-that-failed-and-what-they-mended) |

| Time | Look at | What it shows |
| --- | --- | --- |
| 1 min | [The recording above](docs/media/all.gif), and [one kill on stock virtax](#the-problem) | What changes |
| 2 min | [`prove/everything`](prove/everything) and [what it printed](evidence/2027-01-01-thousand-0.1.30/console/everything.txt) | Every process killed, and what is checked after it |
| 2 min | [On a real server](#on-a-real-server) | 500 machines killed at once, with no hypervisor under them |
| 2 min | [A database and open sessions](#a-database-and-open-sessions) | Transactions held open through an upgrade, a double kill, a broken build and a rollback |
| 5 min | [`kernel/ninelives.c`](kernel/ninelives.c), 357 lines | How a process is made in the memory of a dead one |
| 5 min | [docs/design.md](docs/design.md) | The keeper, the journal, and the write in the middle |
| 5 min | [The fork of virtax](https://github.com/LSUDOKO/virtax/compare/v0.1.30...nine-lives), or [`patches/`](patches) | Twelve commits on virtax 0.1.30, each with one purpose |
| 5 min | [Death at 26 places](#death-at-each-of-26-places) | Why "at any instruction" is more than luck |
| 2 min | [boxd-sh/virtax#2419](https://github.com/boxd-sh/virtax/issues/2419) | A fault of virtax that these proofs found, confirmed and fixed in 0.1.24 |
| 2 min | [The replay](https://nine-lives.adoranto737.workers.dev/runs) | Each of 9,100 deaths and the answers around it |
| 10 min | [`./try`](#try-it) on an empty server | Three kills of the monitor during SQLite commits, and one of monitor and keeper together |
| 5 min | [When the whole server is lost](#when-the-whole-server-is-lost) | The same machine on another server, its memory, disk and connections with it, and what that costs |
| No server | `./try --offline` | Checks the archived runs on a laptop |

**What it does with virtax.** It changes the monitor itself: 40 files, 4,754 lines added and 98 taken away. The new monitor builds the machine with virtax's own `prepare` and `restore`, the code that moves machines between servers. The worker, the storage server, the control plane and virtax's kernel module are as virtax ships them. Our own module is beside them: `ninelives install` loads it, and `--no-module` leaves it out.

**What was hard.**

- KVM answers only the address space that made a machine, so passing descriptors to another process does not help. The keeper has to share the monitor's memory and still outlive it.
- When the last process of that memory is dead, no process can have it again: `clone` shares only the caller's own. So the kernel itself has to keep the memory and make a process in it.
- The monitor can die at any instruction, with any lock held. So nothing on the way back may take a lock or use the C library's allocator.
- A processor may have stopped at a write to a device. Whether the device had it must be known, or the write is lost or made twice.
- The new monitor can be killed too, in the middle of its work or right after it.
- A crash is worse than a kill. The kernel tells nobody of it until the core dump is written, a panic ends one thread and leaves a monitor that only looks alive, and the write that broke one monitor would break the next.
- The storage server may still be writing for the dead monitor. The machine is not to wait for that, and no old write may land over a new one.

**How it was built.** Each claim here has a proof that anyone can run. For each change to the patch CI runs the kills (100 of each kind), the 26 places, the command that goes on, the shapes, the renewal, the upgrade from the release before, the cost and the unit tests. The runs of 1,000 are started by hand. Runs that failed are [listed](#runs-that-failed-and-what-they-mended) and their data is kept.

## The problem

<p align="center">
  <img src="docs/media/kill.gif" alt="Terminal recording: a client gets thousands of answers over one connection while ninelives kill ends the machine's monitor twice. The machine stands still for 24.3 and 29.1 ms, and the count of answers goes on." width="100%">
  <br><sub><b>A real terminal, in real time.</b> One client, one TCP connection. The monitor is killed twice, the machine stands still for 24.3 ms and 29.1 ms, and the answers go on in order.</sub>
</p>

The same kill on virtax's own monitor. The next answer never comes, and the machine is `stopped`:

<p align="center">
  <img src="docs/media/stock.gif" alt="Terminal recording on stock virtax: kill -9 of the monitor. Answer 1896 never came, timed out. vx machine get says Phase: stopped." width="100%">
</p>

| | virtax 0.1.30 | With Nine Lives |
| --- | --- | --- |
| The monitor crashes or is killed | The machine is gone | The machine stands still for some tens of ms and goes on |
| Memory and running processes | Lost | Kept |
| Open TCP connections | Lost | Kept |
| A command that runs in the machine | Lost | Kept, and with [`tools/exec`](#a-command-that-goes-on) its input and output too |
| The monitor and everything that guards it are killed at once | The machine is gone | The machine goes on, by [the kernel module](#when-nobody-is-left) |
| The storage server dies in the same instant | The machine is gone | The machine goes on, and its disk when the server is back |
| A new build of the monitor | Move each machine away, or restart it | `ninelives renew`, in place |
| A new build that is broken | | The build before it goes on with the machine, and the update stops there |

## Results

> **Read the times as those of this server.** The runs of this section are on GitHub's runners: KVM is nested and the server is shared. The same on [a real server](#on-a-real-server) is below.

All of this is from [one run](https://github.com/LSUDOKO/nine-lives/actions/runs/53139622918) of 1 January 2027, on virtax 0.1.30 with the patches that are released as v0.4.0. Each row is one machine that lived through all of its 1,000 deaths. [All of the data](evidence/2027-01-01-thousand-0.1.30).

| What was killed | Survived | Standstill: half within | 99 of 100 within | Longest | Client's wait: half within | 99 of 100 within | Longest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| The monitor | **1,000 of 1,000** | **16.7 ms** | 26.8 ms | 40.1 ms | 37.4 ms | 77.0 ms | 86.6 ms |
| One of four at random: monitor, keeper, the new monitor at its work, or just after | **1,000 of 1,000** | **18.7 ms** | 56.0 ms | 69.3 ms | 58.5 ms | 128.0 ms | 146.9 ms |
| Each new monitor within 3 ms of having the machine | **1,000 of 1,000** | **16.2 ms** | 90.3 ms | 145.0 ms | 53.8 ms | 132.6 ms | 230.6 ms |
| The monitor, by the signal of a fault: SIGSEGV, SIGBUS, SIGILL or SIGABRT | **1,000 of 1,000** | **17.0 ms** | 45.0 ms | 157.1 ms | 31.1 ms | 97.9 ms | 172.5 ms |
| *virtax's own monitor, for comparison* | 0 of 1 | | | | | | |
| *Monitor and keeper in the same instant, without [the module](#when-nobody-is-left)* | 0 of 1 | | | | | | |

<p align="center">
  <img src="docs/media/chart-kills.png" alt="Five scatter charts of 1,000 deaths each, with the standstill of each. The medians are 16.7 ms, 18.7 ms, 16.2 ms, 17.0 ms and 13.3 ms." width="100%">
</p>

What the four machines did meanwhile, and what they lost:

| | Monitor | Mixed | Young | Crash | Together |
| --- | ---: | ---: | ---: | ---: | ---: |
| Answers over one TCP connection, in order | 139,680 | 238,062 | 249,514 | 144,742 | **771,998** |
| Disk blocks written, read back and compared | 139,026 | 283,991 | 265,492 | 165,122 | **853,631** |
| Steps counted in memory | 18,158,000 | 31,851,000 | 32,383,500 | 19,425,500 | **101,818,000** |
| Answers lost, repeated or out of order | 0 | 0 | 0 | 0 | **0** |
| Blocks that differed | 0 | 0 | 0 | 0 | **0** |
| Boots | 1 | 1 | 1 | 1 | |
| Descriptors of the monitor after the first death, and after the last | 72, 81 | 83, 83 | 71, 79 | 71, 79 | |

<details>
<summary><b>How to read these times</b></summary>
<br>

- **Standstill** is from the kill to the moment the next monitor has the machine. The keeper notices a kill 0.2 ms after the signal in the median.
- **The client's wait** is for the one answer that the kill held up. It is longer than the standstill: the new KVM machine starts with empty page tables. The [paired memory experiment](evidence/2026-12-29-transfers) measures a separate first-access cost. It does not establish how much of this client wait came from page tables.
- In the second row 224 kills hit the keeper alone. The machine does not stand still for those, and a new keeper is made.
- In the third row two monitors die shortly after one another. The standstill is that of the second death, and the wait is for both.
- In the fourth row the time includes what the kernel takes to stop a program that crashed, before anybody can hear of it: the keeper knows of a crash after 5.3 ms in the median.
- **The disk** comes later than the machine where the storage server still has requests of the dead monitor in hand. In the first row it goes on after 20.2 ms in the median, after 36.7 ms in 99 of 100 and after 45.7 ms at the longest.
- **The tail** varies from server to server. Of these 4,000 deaths nine took more than 100 ms, eight of them of the new monitor and one by a crash, and the longest 157.1 ms. In [the run behind v0.3.0](evidence/2026-12-28-moved) 30 of 4,000 did, up to 361.7 ms, and there the time went where the kernel starts the new process. I suspect the shared hosts, and have not shown it.
</details>

<p align="center">
  <img src="docs/media/proof-kills.png" alt="Console output of prove/kills: 1,000 kills, 1,000 survived, and nine checks that say ok" width="100%">
  <br><sub>What the proof itself printed: <a href="evidence/2027-01-01-thousand-0.1.30/console/kills-monitor.txt">whole output</a>, <a href="evidence/2027-01-01-thousand-0.1.30/nine-monitor.json">each kill as JSON</a>. The pictures of terminals on this page are drawn from such output and from <a href="evidence/2027-01-01-recorded">recorded sessions</a>.</sub>
</p>

<p align="center">
  <img src="docs/media/film-thousand.gif" alt="From the film: a bar for each of 1,000 kills, and the words 1,000 of 1,000" width="720">
  <br><sub>1,000 kills in the project's film, which is of v0.2.0: a bar for each, drawn from <a href="evidence/2026-12-27-crashes">that run's data</a>.</sub>
</p>

### When nobody is left

One kill may take the monitor and its keeper together: that of their control group, or the kernel's own when the host is short of memory. With [`kernel/ninelives.c`](kernel/ninelives.c), which `ninelives install` loads, the machine goes on all the same. The module holds the memory and the descriptors that the last process leaves, and has the kernel make the next keeper in them. [How it works](docs/design.md#when-nobody-is-left).

These are of [the same run](https://github.com/LSUDOKO/nine-lives/actions/runs/53139622918). Each row is one machine that lived through all of its deaths:

| What was killed | Survived | Standstill: half within | 99 of 100 within | Longest | Client's wait: half within | 99 of 100 within | Longest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Monitor and keeper, one right after the other | **1,000 of 1,000** | **18.9 ms** | 47.8 ms | 95.5 ms | 32.8 ms | 104.9 ms | 135.7 ms |
| Both by the kernel in one step (`cgroup.kill`) | **1,000 of 1,000** | **13.3 ms** | 47.7 ms | 151.5 ms | 28.8 ms | 73.5 ms | 161.6 ms |
| Both by the kernel's out-of-memory killer, set off by hand | **40 of 40** | **25.5 ms** | 64.9 ms | 64.9 ms | 50.6 ms | 118.2 ms | 118.2 ms |
| The monitor, then the keeper at its work, and at times the next monitor or keeper too | **1,000 of 1,000** | **25.5 ms** | 96.6 ms | 233.5 ms | 50.4 ms | 130.9 ms | 250.6 ms |
| One of four at random, as above | **1,000 of 1,000** | **15.3 ms** | 70.3 ms | 145.4 ms | 45.0 ms | 105.5 ms | 177.0 ms |
| *Monitor and keeper, without the module* | 0 of 1 | | | | | | |

[`prove/everything`](prove/everything) goes further: it ends every process that virtax has on the server, two machines' monitors and keepers with the rest. In 10 of 10 rounds both machines went on, after 16.9 to 37.1 ms. virtax itself was back after 5 to 45 s, for systemd waits longer before each start. Meanwhile one machine had asked the other 96,489 questions over one TCP connection, the slowest answer took 50.0 ms, and none was lost. The boot was the same, and each of 18,363 disk blocks read back right.

[`prove/many`](prove/many) does it to a full server. On a runner with 4 processors, 20 machines had their monitors killed in the same 3 ms, five times, and went on after 41 to 239 ms. In five more rounds every process of virtax went with them, 21 machines at once, and all went on after 30 to 200 ms. Every one of the 20 TCP connections lasted the whole time ([data](evidence/2027-01-01-thousand-0.1.30/many-all-of-virtax.json)).

What it asks of you: what virtax's own module asks, `gcc`, `make` and the kernel's headers. Where the server has DKMS, as a virtax worker does, DKMS builds the module, signs it with the server's own key and builds it again for each new kernel. So it loads **with Secure Boot on**: in a machine with Secure Boot, the signed module was loaded, the same module without its signature was refused, and a small KVM machine outlived 20 of 20 kills of every process that held it ([`prove/secure-boot`](prove/secure-boot), [what it said](evidence/2027-01-02-secure-boot)). If the key is not enrolled yet, `install` puts the monitor in place all the same, without the module, and prints the command that enrols it. Without DKMS, run `ninelives hold` after an update of the kernel. [Earlier runs, and the ones that failed](evidence/2027-01-01-held).

## On a real server

GitHub's runners are virtual machines on shared hosts. So the released monitor also went through the proofs on a whole server of its own: an AWS `m5zn.metal` with 48 processors, 188 GiB and **no hypervisor under it**. 15,915 deaths, and every machine went on from each.

<p align="center">
  <img src="docs/media/chart-real.png" alt="A dot for each of 200 machines in each of ten rounds, and of 201 machines in each of five: when it ran again after the first kill. All of them by 234 ms, and by 345 ms when all of virtax was killed." width="100%">
</p>

| What is killed at once | Rounds | Machines that went on | Half of them within | The last one after |
| --- | ---: | ---: | ---: | ---: |
| The monitor of each of 200 machines | 10 | **2,000 of 2,000** | 135.7 ms | 234.1 ms |
| Every process of virtax, 201 machines on it ¹ | 5 | **1,005 of 1,005** | 223.9 ms | 344.9 ms |
| The monitor of each of 500 machines | 5 | **2,500 of 2,500** | 438.5 ms | 742.1 ms |
| Every process of virtax, 501 machines on it ¹ | 3 | **1,503 of 1,503** | 696.9 ms | 1,175.7 ms |

| What is killed | Survived | Standstill: half within | 99 of 100 within | Longest | Client's wait: half within | On GitHub: standstill, wait |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| The monitor, with `kill -9` | **1,000 of 1,000** | 20.3 ms | 36.5 ms | 67.0 ms | 22.5 ms | 16.7 ms, 37.4 ms |
| The monitor, by a crash | **500 of 500** | 16.6 ms | 47.7 ms | 113.7 ms | 18.5 ms | 17.0 ms, 31.1 ms |
| Each new monitor, within 3 ms of having the machine | **500 of 500** | 26.3 ms | 55.7 ms | 66.7 ms | 35.4 ms | 16.2 ms, 53.8 ms |
| One at random: monitor, keeper, the new monitor at its work, or just after | **500 of 500** | 24.1 ms | 90.4 ms | 105.1 ms | 27.8 ms | 18.7 ms, 58.5 ms |
| The monitor and the storage server together | **60 of 60** | 23.8 ms | 35.3 ms | 35.3 ms | 25.3 ms | 16.5 ms, 37.6 ms |
| Monitor and keeper, one right after the other ¹ | **500 of 500** | 34.6 ms | 56.8 ms | 71.5 ms | 36.8 ms | 18.9 ms, 32.8 ms |
| The monitor, then the keeper at its work ¹ | **1,000 of 1,000** | 34.1 ms | 110.7 ms | 127.6 ms | 37.0 ms | 25.5 ms, 50.4 ms |
| Monitor and keeper in one step, by the kernel ¹ | **1,000 of 1,000** | 22.4 ms | 51.9 ms | 71.1 ms | 24.4 ms | 13.3 ms, 28.8 ms |
| Both by the out-of-memory killer ¹ | **40 of 40** | 23.2 ms | 49.5 ms | 49.5 ms | 25.1 ms | 25.5 ms, 50.6 ms |
| The monitor of a big machine ² | **100 of 100** | 29.7 ms | 56.4 ms | 56.4 ms | 32.2 ms | 14.7 ms, 25.7 ms |

¹ With the kernel module loaded. ² 16 processors and 62 GiB, 16 GiB of it written before the first kill and read back after the last.

Two thirds of the standstill here are Linux itself, in one call of its network threads. With one setting of the kernel the standstill of a single machine falls **from 24 to 8.5 ms**. [Where the time goes, what it costs, and how to run all of it on a server of yours](docs/real-server.md) · [All of the data, and the recordings](evidence/2027-01-01-real-server)

## When the whole server is lost

`ninelives install` keeps a machine on its server. `ninelives standby`, new in v0.5.0, puts a [changed worker and storage server](https://github.com/LSUDOKO/virtax/compare/nine-lives...nine-lives-twin) in place as well, and they keep it when that server is gone: **the same machine, with its memory, its processes, its disk and its open TCP connections, goes on at another server.** It is a live move that never ends. As soon as the machine has something to send, its state, the pages it wrote and a mark in the log of each disk go to the server that stands by, and what the machine sends is held back until that server has them. So nobody outside has seen an answer that the other server does not know of. When one of the two is lost, virtax's own cluster log says which has the machine, never a clock.

| What happened | Survived | The client waited, at most |
| --- | ---: | ---: |
| The server's Linux reset, or panicked | **8 of 8** | 4.0 s |
| The server cut from the network | **3 of 3** | 4.0 s |
| virtax's worker and storage server killed, and left dead or started again at once | **4 of 4** | 4.0 s |
| The server that stands by reset | **2 of 2** | 2.1 s |
| The server terminated through the EC2 API, and never back | **1 of 1** | 4.0 s |
| *The same reset with nobody standing by* | *0 of 1* | *its connection was reset* |

After each turn the disk was read anew, with the page cache dropped and the lost server back, and SQLite checked. That is how the proof found two ways to lose data in this change, both [mended, with a test each](docs/lost-server.md#faults-it-met).

**It has a price, so it is asked for with a label.** While a server stands by, a question now and then is answered after 8.5 ms on AWS, not 0.9 ms. A machine that computes gets 93 to 95% of its work done, and one that writes over much memory all the time slows to a crawl. After a loss `ninelives guard` has the next server stand by. The release went through 8 losses in a row under two machines at once, one of them with 4 processors and 4 GiB, the other with PostgreSQL 17, on nested KVM. These were resets and terminations of cloud servers: nobody pulled a plug. [How it works, and all of the numbers](docs/lost-server.md) · [The data](evidence/2027-01-02-lost-server) · [Run it](experiments/lost_server)

<p align="center">
  <img src="docs/media/boundary.png" alt="Table in three parts. Nine Lives, installed: a dead monitor, monitor and keeper together, every process of virtax, the storage server as well, and a broken new build. With a second server that stands by: the server's Linux reset or panicked, the server cut from the network, and the server that stands by lost. In both the same machine goes on. Experiments: a second copy answers in its place." width="100%">
</p>

## Beyond one server: experiments

These came before the change above, and ask the same question in other ways. In each, a second copy answers in the place of the first, and something has to stay up for that. **None of them shows the same virtax machine going on after its server is gone.** [The section above](#when-the-whole-server-is-lost) does.

| Question | What ran | What came of it | What has to stay up |
| --- | --- | --- | --- |
| Is a payment that was answered still there when the database's machine stops? | PostgreSQL 17 in virtax machines, with a synchronous standby on the same server | All 5 payments and 10 inserts were on the standby. [Details](docs/continuity.md) | The server, and the standby |
| Does a client get its answer when the other server goes silent? | SQLite in virtax machines on two runners, each of its own cluster. All of virtax on the first was killed after a commit and before the answer | 2 of 2: the second answered by itself, and no answer was lost or doubled. It took 27 and 28 s, nearly all of it the lab's transport. [Details](docs/failover.md) | The gateway, its journal, and the second server |
| Can a client keep one connection while a stock monitor is killed under it? | A copy forked from a virtax point, kept warm. Three trials of 300 synced writes under load | 900 of 900 answered, the slowest after 44.1 ms. [Details](docs/warm.md) | The gateway, the copy, and the server |
| Can the survivor make a new copy, and lose another? | Six virtax machines over the run. Two monitors killed, each time a new copy forked and 32 writes replayed | 300 of 300 payments on one connection, the slowest after 954.7 ms. [Details](docs/regrow.md) | The gateway, the survivor, and the server |
| Do two loaded copies hide a pause? | The same reads sent to two machines through 240 kills and renewals | All 16,271 first answers within 86 ms. The machine that was interrupted took up to 600 ms. [Details](docs/failover.md) | One of the two copies |
| Can a whole Linux go on at another host? | A Linux guest with two processors in **QEMU, not virtax**, copied to a second runner. Its receipts are in a virtax machine there | 2 of 2: 600 writes, the slowest after 11.9 ms, 276 of them after the loss was known. [Details](docs/host-loss.md) | The second host |
| Can a decision outlive the server that made it? | Three runners vote, with the votes in virtax machines. What they run is a **4 KiB program in bare KVM** | The two that were left found the decision, and nothing ran twice. [Details](docs/quorum.md) | Two of the three voters |

The servers here are GitHub's runners, and what they sent each other went through GitHub's artifacts. No server had its power cut: the processes were killed and the host's kernel lived on. A check of the power through Redfish was tried against simulated answers only. The rules for who may answer are [modelled in TLA+](model), and the check of the model must fail when one of its rules is taken out. Each page has its failed runs too.

Two of the ideas came from other entries: answers held until a copy has them from [Keepsake](https://github.com/iftikar0016/keepsake), work on more than one server from [Astride](https://github.com/mohamedwael201193/astride).

## Try it

Without KVM, run `./try --offline` from this checkout to [check the archived experiments](#for-judges).

For a **live run**, use a disposable Ubuntu 26.04 x86-64 host with `/dev/kvm` and passwordless sudo. Setup installs virtax if missing, configures SSH and networking on a fresh server, and replaces the monitor.

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
./try
```

A [SQLite writer](prove/receipts.py) commits numbered receipts with WAL and full synchronization. The script kills the monitor three times, and then the monitor and its keeper together. Before the first kill and after each recovery it reads a consistent snapshot, checks SQLite integrity and verifies every receipt number and amount. A different boot or writer ID, missing row or stalled count fails the run. The writer stops adding rows at 100,000.

<p align="center">
  <img src="docs/media/proof-try.png" alt="Console output of ./try: three kills of the monitor, then monitor and keeper together. Each time the same boot and writer, and SQLite is OK. PASS with 1059 consecutive receipts." width="100%">
  <br><sub><a href="https://github.com/LSUDOKO/nine-lives/actions/runs/53177397959">The run</a> · <a href="evidence/2027-01-01-four-kills/console/try.txt">Output</a></sub>
</p>

### Which build should I use?

The one for the virtax that the server runs: the installer refuses any other. v0.5.1, v0.5.0 and v0.4.0 are for virtax 0.1.30, and [v0.3.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.3.0) is for 0.1.25. On an empty server `./try` takes the latest release and installs the virtax that it is for. `tools/build` makes the same monitor from source, and `./try` uses what it finds in `out/`.

### On a server that runs virtax 0.1.30 already

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
curl -fsSLO https://github.com/LSUDOKO/nine-lives/releases/download/v0.5.1/virtax-vmm
chmod +x virtax-vmm
sudo ./ninelives install virtax-vmm   # The kernel module and the monitor. Machines that run now are left alone.
sudo ./ninelives undo                 # Puts virtax's own monitor back.
```

## Use it

`ninelives` is one Python file with nothing to install. It needs root, for the monitors are root's.

| Command | What it does |
| --- | --- |
| `ninelives status` | Every machine on this server, its monitor, keeper and lives |
| `ninelives watch` | The same, as it changes |
| `ninelives history MACHINE` | Each death: when, how long the machine stood still, how long after it its disks went on, how many new monitors were tried in vain |
| `ninelives kill MACHINE` | Ends its monitor with SIGKILL, and says what came of it. Refuses if the machine has no keeper |
| `ninelives install FILE` | Loads [the kernel module](#when-nobody-is-left), unless you say `--no-module`, and puts a patched `virtax-vmm` in the place of the one that is there. It refuses one that is for another release of virtax than the server runs, unless you say `--anyway` |
| `ninelives renew [MACHINE...]` | Has machines go on under the build that is installed now, one after the other |
| `ninelives hold` | The module alone, after an update of the kernel or where `install` went on without it. Machines that start or are renewed from then on also outlive one kill of monitor and keeper |
| `ninelives standby FILE` | Puts the patched `virtax-worker`, which is the worker and the storage server, in the place of virtax's and starts both services again. Running machines go on. It can then have a second server [stand by](docs/lost-server.md#use-it) |
| `ninelives guard` | Runs until it is stopped. Has a server stand by for each machine with the label `standby=true`, and the next one after a loss. Wherever `vx` runs |
| `ninelives undo` | Puts virtax's own programs back, and takes the module away |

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
  <img src="docs/media/renew.gif" alt="Terminal recording: ninelives install, then ninelives renew. Five machines go on under the new build after 75.9, 184.2, 164.9, 77.4 and 37.4 ms, while a client keeps getting answers." width="100%">
  <br><sub>Five running machines get a new build. The client's connection to the first of them holds.</sub>
</p>

Use the CLI from this checkout after installing a new patched build. The example uses a 100 ms pause budget. Choose one that fits the application.

```sh
sudo ./ninelives renew --dry-run --json           # ordered IDs, no signals
sudo ./ninelives renew --limit 1 --max-pause-ms 100
sudo ./ninelives status
```

Check the first machine’s application and `sudo ./ninelives history MACHINE`. **Only if healthy**, run `sudo ./ninelives renew --max-pause-ms 100` to continue with outdated monitors. Naming machines explicitly forces renewal in the given order, even for current builds.

If the new build cannot take a machine on, the machine goes on under the build it had, and `renew` leaves the others alone. One operator at a time may change a server, a check of your own inside the guest can stop a roll-out, and a canary can be watched while the rest follow: [Operating it with care](docs/operate.md).

**From the release before.** Six machines at work under Nine Lives v0.3.0, which was made for virtax 0.1.25, went on under this build after 19.4, 19.6, 20.3, 21.2, 33.8 and 42.0 ms, then back to the old build, and on to the new one again. None was started again, and none lost a block of its disk. CI does this for each change ([data](evidence/2027-01-01-thousand-0.1.30/upgrade.json)).

### A command that goes on

`vx machine exec` talks to the machine through its monitor and breaks with it. The command need not. virtax's own init keeps a command that was given a name, and counts the bytes of each direction. `tools/exec` starts a command that way and joins it again after each death:

```sh
tools/exec MACHINE -- COMMAND     # As vx machine exec, with uv or the Python package virtax.
```

<p align="center">
  <img src="docs/media/exec.gif" alt="Terminal recording: a counting command started with vx machine exec stops at the first kill of the monitor. The same command started with tools/exec goes on through two kills, with the same pid and no number missing." width="100%">
  <br><sub>First through <code>vx</code>, then through <code>tools/exec</code>. Same command, same kills.</sub>
</p>

[`prove/stream`](prove/stream) typed 8,191,654 bytes to one command through 50 deaths of the monitor and read 1,411,527 back. Every line was answered once and in order, by one process, whose exit code came through at the end. `vx machine exec` beside it ended at the first death.

The patch leaves streams alone. This is 100 lines of Python on virtax's own feature, and it works only for commands that are started this way.

## How it works

<p align="center">
  <img src="docs/media/architecture.png" alt="Diagram. The monitor, the journal and the keeper share one address space. The keeper sleeps on the monitor's pidfd. After a death it reads the journal and KVM, and starts a new monitor, which maps the guest memory by name, is handed the taps and joins the storage server again." width="100%">
</p>

When a monitor dies, most of its machine is still there. Guest memory has a name in virtax's kernel module. Registers stay in KVM as long as somebody has the descriptors open. Disks are served by virtax's storage server, a process of its own. Two things are missing: somebody who has the descriptors, and what the devices were told.

1. **A keeper.** The monitor starts a second process with `clone(CLONE_VM | CLONE_FILES)`. It shares the monitor's memory and descriptors, so KVM still answers it, but a SIGKILL of the monitor does not reach it. It sleeps on the monitor's pidfd and costs one stack.
2. **A journal.** What the devices were told (ring addresses, features, interrupt vectors) is written down before the machine goes on from the write. Each part has two pages, and one store puts a page in use. So a monitor can die at any instruction and the journal is whole. [26 places](#death-at-each-of-26-places) between such stores are each tried.
3. **The write in the middle.** Each page says for which exit of which processor it was written. That settles whether a device had the write a processor stopped at:

   | The processor stopped at | The keeper | So |
   | --- | --- | --- |
   | A write that the journal has | does nothing | it is not made twice |
   | A write that the journal does not have | takes it from the page KVM shares, and the new monitor makes it | it is not lost |
   | A read | drops it, for KVM has not moved past it | the machine reads again |

4. **The hand-over.** The keeper joins registers and journal into the format in which virtax moves machines, and starts a new monitor. That one runs virtax's own `prepare` and `restore`.
5. **One owner.** One compare-and-swap in shared memory says whose the machine is. If a new monitor fails before that, the keeper tries another, for up to 40 seconds.
6. **The disks follow.** The storage server may still write for the dead monitor. Only the disk waits for that: the machine runs, and its requests wait in its own memory.

<p align="center">
  <img src="docs/media/takeover.png" alt="Sequence of a takeover: SIGKILL at 0 ms, read the machine from 0.0 ms, stop what served it from 4.3 ms, start the new process from 4.8 ms, prepare from 8.0 ms, restore from 10.4 ms, the processors run at 14.4 ms" width="100%">
</p>

<p align="center">
  <img src="docs/media/chart-stages.png" alt="Where 14.4 ms go: read the machine 4.3, stop what served it 0.6, start the new process 3.1, prepare 2.4, restore 4.0" width="100%">
  <br><sub>Measured on v0.3.0. Drawn from <a href="evidence/2026-12-28-moved/stages.json">stages.json</a>, which <a href="docs/media/src/stages.py">stages.py</a> reads from the monitors' own log.</sub>
</p>

<table>
<tr>
<td width="50%"><img src="docs/media/film-keeper.gif" alt="From the film: the keeper, a small lamp, next to the monitor, a large one, with clone(CLONE_VM | CLONE_FILES) above"><br><sub><b>The keeper.</b> A second process in the same memory. From the film.</sub></td>
<td width="50%"><img src="docs/media/film-kill.gif" alt="From the film: the monitor goes out and another comes on, slowed 195 times, standing still for 17.7 ms while its client waited 37.3 ms"><br><sub><b>One kill, slowed 195 times.</b> The times are those of an earlier recording.</sub></td>
</tr>
</table>

[docs/design.md](docs/design.md) has all of it, and [docs/decisions.md](docs/decisions.md) the ways that were not taken.

## When the monitor crashes

SIGKILL is the mildest way to die. A monitor that breaks by itself brings three troubles of its own:

| Trouble | On its own | Now |
| --- | --- | --- |
| **The core dump** | The kernel tells nobody of the death until the dump is written. The machine would stand still for that long | No dump. The signal, the instruction and the address go to the monitor's log |
| **A panic** | It ends one thread. The monitor lives on with a processor that does not run, and nobody notices | A panic of a thread that serves the machine ends the monitor, and the keeper takes over |
| **The same write again** | The write that broke the monitor is made by the next one, and breaks it as well | The keeper sees at which write a new monitor crashed and leaves it out for the next. `ninelives history` and the log say so |

The third is for a machine that has found a write which crashes its monitor. It loses that one write and lives.

<p align="center">
  <img src="docs/media/film-crash.gif" alt="From the film: a monitor breaks into pieces, its keeper lights the next one, the write that broke it is left out, and the machine runs before its disk is joined again. Above it: death at 26 places, 237 deaths, nothing made twice" width="720">
  <br><sub><b>A crash, from the film.</b> The monitor breaks, the write that broke it is left out, and the disk follows the machine.</sub>
</p>

## Everything that was tested

| Proof | What it does | Result |
| --- | --- | --- |
| [`prove/kills`](prove/kills) | Kills the monitor, the keeper or the new monitor of a machine that counts, writes its disk and answers | 9,100 of 9,100 survived, 11 checks each |
| [`prove/points`](prove/points) | Has the monitor die at each of 26 named places, in four ways | 237 deaths survived, nothing made twice or lost |
| [`prove/kills --cpus 4 --memory 4G --fill 1536`](prove/kills) | Kills the monitor of a bigger machine, with memory written before and read back after | 1,000 of 1,000 survived, the memory as it was |
| [`prove/kills --target storage`](prove/kills) | Kills the monitor and the storage server at once, with writes of the disk in flight | 60 of 60 survived, no block lost |
| [`prove/kills`](prove/kills) with [the module](#when-nobody-is-left) | Kills monitor and keeper together, in five ways | 4,040 of 4,040 survived |
| [`prove/everything`](prove/everything) | Ends every process of virtax on the server at once, under two machines | Both went on, 10 of 10 times |
| [`prove/many`](prove/many) | Ends the monitors of 20 machines at once, and then all of virtax under 21 | All went on, 10 of 10 times, over 20 open connections |
| [`prove/stream`](prove/stream) | Types to a command in the machine through 50 deaths | Every byte right, both ways |
| [`prove/shapes`](prove/shapes) | Kills after, and in the middle of, what is done to a machine | 15 of 15 |
| [`prove/renew`](prove/renew) | Puts a new build under machines that work, then a broken one | All went on; the broken build was given up at the first |
| [`prove/renew --back`](prove/renew) | From v0.3.0, made for virtax 0.1.25, to this build, back, and on again | All went on, the longest pause on the way to this build 355 ms |
| [A database](#a-database-and-open-sessions) | Changes and kills the monitor under PostgreSQL five times, with transactions open | 15 of 15 committed on the same sessions |
| [`prove/shrink`](prove/shrink) | Gives a machine processors and takes them back. Kills nothing | Stock: 1 of 16 tries failed. Patched: 0 of 16 |
| [`prove/cost`](prove/cost) | Measures a machine that nobody kills, on both monitors in turns | [No steady cost in speed, 0.2 MiB of memory](#what-it-costs) |
| [`prove/probes`](prove/probes) | Asks the kernel alone, with no virtax: does a KVM machine outlive a kill of any of its holders? | Passes |
| [`./try`](try) | The whole way on an empty server | Passes on the released build |
| [Unit tests](#unit-tests) | The monitor, the tool, the website | 333, 187 and 37 pass |

### Death at each of 26 places

A kill from outside hits whatever instruction the monitor happens to be at, and might never hit the few that lie between two stores. So the patch names 26 places where something is half done: before an exit is marked as served, after a part of the journal is written and before it is in use, before a new monitor says that the machine is its own. A build for this proof alone can be told to die at each.

`prove/points` does so by SIGKILL, by a bad address, by `abort` and by a panic, while four processors write to and read from a device that counts how often. Each processor knows what the count must be.

<p align="center">
  <img src="docs/media/proof-points.png" alt="Console output of prove/points: how many deaths there were at each of the 26 places, and six checks that say ok" width="100%">
  <br><sub><a href="evidence/2027-01-01-thousand-0.1.30/console/points.txt">Output</a> · <a href="evidence/2027-01-01-thousand-0.1.30/points.json">JSON</a></sub>
</p>

237 deaths, 2 to 28 at each place, all survived: no write made twice, none lost. It found one fault that thousands of random kills had not: [a panic in the instant after the machine changed hands](#runs-that-failed-and-what-they-mended).

### A bigger machine

The four machines above have 2 processors and 512 MiB. This one has 4 processors and 4 GiB, and 1.5 GiB of its memory were written with random bytes before the first kill. All 1,000 deaths were survived, with a median standstill of 14.7 ms, 37.2 ms in 99 of 100 and 112.1 ms at the longest. After the last one the machine read the 1.5 GiB back, and their digest was the same ([data](evidence/2027-01-01-thousand-0.1.30/nine-big.json)).

### With the storage server gone as well

virtax's storage server is a process too. [`prove/kills --target storage`](prove/kills) killed it and the monitor at once, 60 times, while the machine wrote to its disk. The machine went on after 16.5 ms in the median, 23.2 ms at the longest, and its disk when the new storage server was up, 592.0 ms after the death in the median. 27,869 blocks were read back, none of them wrong ([data](evidence/2027-01-01-thousand-0.1.30/nine-storage.json)).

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
| 2 | While it is paused: it stays paused, goes on when it is resumed, and does not count the 30 seconds between | ok |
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

[Output](evidence/2027-01-01-thousand-0.1.30/console/shapes.txt) · [JSON](evidence/2027-01-01-thousand-0.1.30/shapes.json)

</details>

### A database and open sessions

PostgreSQL 17 ran in one virtax machine, a synchronous standby in another, and the clients in a third. Each of three sessions opened a transaction, wrote, and waited with it open until the monitor under the database had been changed or killed. Only then it committed.

| What was done to the monitor | The machine stood still |
| --- | ---: |
| Upgraded, v0.3.0 to v0.4.0 | 13.5 ms |
| Killed together with its keeper | 9.3 ms |
| Given a build that kills itself, so the build before went on | 16.2 ms |
| Rolled back to v0.3.0 | 10.2 ms |
| Upgraded again | 16.5 ms |

The sessions were the same from the first to the last, all 15 transactions committed, and the machine never started again. In [a second run](https://github.com/LSUDOKO/nine-lives/actions/runs/53178454124) a WebSocket gateway and a Redis server, each in a machine of its own, lost monitor and keeper together and were then renewed. One WebSocket and one Redis connection carried all five messages through it, and no pause was longer than 18.6 ms. Each is one run with little load: they show that sessions outlive these deaths, not how fast a busy database is through them. [The run](https://github.com/LSUDOKO/nine-lives/actions/runs/53177815430) · [Data](evidence/2027-01-01-bank/concurrent.json) · [How it was done](docs/continuity.md)

### A new build, and a broken one

Six machines at work went on under a new build after 13.8, 15.6, 17.1, 43.6, 47.1 and 59.0 ms. None was started again, and none lost a block of its disk. Then a build that cannot run was installed. The first machine went on under the build before it, and the others were left alone.

<details>
<summary><b>The whole output</b></summary>
<br>
<p align="center">
  <img src="docs/media/proof-renew.png" alt="Console output of prove/renew: seven machines renewed, then a broken build is given up at the first machine, and four checks say ok" width="100%">
  <br><sub>The seventh machine is the client that asks. <a href="evidence/2027-01-01-thousand-0.1.30/console/renew.txt">Text</a> · <a href="evidence/2027-01-01-thousand-0.1.30/renew.json">JSON</a></sub>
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
| The patched monitor | 333 pass in CI. 112 more need `/dev/kvm` and are left out there, as virtax marks them. The patches add 31: 29 run in CI, and two, for an interrupt masked as its monitor died and for a disk that is still to come, are run by hand | `tools/build test` |
| `ninelives`, the tool | 34 pass | `python3 tests/test_ninelives.py` |
| All the Python: those 34, the proofs' own code, and the records of the experiments | 162 pass | `python3 -m unittest discover -s tests` |
| [The part for two servers](docs/lost-server.md#tests), in virtax's own suites | 3,087 pass, and one fails that fails on untouched virtax 0.1.30 too | `cargo test` |
| The website and its data | 37 pass | `cd site && bun run check` |

<details>
<summary><b>The tests of the patches, as CI printed them</b></summary>
<br>
<p align="center">
  <img src="docs/media/proof-tests.png" alt="Console output of the unit tests of the patches. In all 331 passed, 0 failed, 112 ignored, of v0.4.0" width="100%">
  <br><sub><a href="evidence/2027-01-01-thousand-0.1.30/console/unit-tests.txt">All of them</a></sub>
</p>
</details>

## What it costs

A machine that nobody kills pays 0.2 MiB more memory for its monitor, in every run. In speed no steady cost shows, but the runs are noisy. A new machine is ready a little later. These are ten CI runs of 1 January 2027 on virtax 0.1.30, seven with the patches of v0.4.0 and three with those of some hours before, each with four machines of either kind in turns:

| Over ten runs | Mean difference | 95% interval of the mean | Lowest | Highest |
| --- | ---: | ---: | ---: | ---: |
| Disk reads per second | +0.8% | −0.6 to +2.3% | −2.1% | +5.0% |
| Synced disk writes per second | +2.6% | −6.8 to +12.0% | −23.8% | +27.3% |
| Network round trips per second | +3.4% | −0.3 to +7.1% | −3.0% | +12.4% |
| Compute | +0.3% | −2.4 to +3.1% | −8.1% | +7.0% |
| **Time until ready (less is better)** | **+6.0%, 0.08 s** | +0.5 to +11.5% | −5.3% | +20.5% |
| Memory of the monitor | +202 KiB | | +186 KiB | +236 KiB |

The last of the ten ran with the kernel module, the others without it. [What each run printed](evidence/cost-v0.4.0).

<p align="center">
  <img src="docs/media/chart-cost.png" alt="The patched monitor against stock over ten runs on virtax 0.1.30. Mean differences: disk reads +0.8%, synced writes +2.6%, network round trips +3.4%, compute +0.3%, time until ready +6.0%. Single runs spread from -24% to +27%." width="100%">
</p>

<details>
<summary><b>Earlier releases</b></summary>
<br>

Nine runs of v0.2.0 said much the same:

| Over nine runs | Mean difference | Lowest | Highest |
| --- | ---: | ---: | ---: |
| Disk reads per second | +1.2% | −0.3% | +4.9% |
| Synced disk writes per second | +1.2% | −22.7% | +18.2% |
| Network round trips per second | −2.0% | −6.7% | +1.3% |
| Compute | −0.9% | −8.2% | +3.2% |
| Time until ready (less is better) | +3.3% | −18.2% | +19.1% |

These are all nine CI runs that finished with the patches of v0.2.0, each with four machines of either kind in turns. One run has synced writes 23% slower, another 18% faster. So a cost of some percent could hide there, most likely in the time until a machine is ready. The data is in [evidence/cost-v0.2.0](evidence/cost-v0.2.0). Five runs with the patches of v0.3.0 show no steady cost either: disk reads +1.9%, synced writes −2.6%, network round trips 0.0%, compute −2.3% and time until ready +1.2% in the mean, with zero within the 95% interval of each, 167 to 266 KiB more memory, and again a wide spread, up to 28% either way for a single run ([data](evidence/cost-v0.3.0)). An earlier version of this page gave the means of 18 runs of older builds, which are in [evidence/all-runs](evidence/all-runs).

</details>

## Faults found in virtax

### Every report

As of 2 January 2027: 63 reports. virtax's maintainer confirmed or fixed every one: 56 are fixed in virtax 0.1.24 to 0.1.30, and 7 are confirmed and open. [`docs/found.md`](docs/found.md) and [`upstream/`](upstream) have the lines, the tests and the mends.

<details>
<summary><b>All 63</b></summary>
<br>

| Report | Fault | State |
| --- | --- | --- |
| [#2419](https://github.com/boxd-sh/virtax/issues/2419) | An interrupt raised by vhost or the storage server while its MSI-X vector is masked is lost, and the device can stay silent | Closed as completed |
| [#2421](https://github.com/boxd-sh/virtax/issues/2421) | The storage server's thread for a dead vmm's session can delete the socket of the volume's next session | Closed as completed |
| [#2422](https://github.com/boxd-sh/virtax/issues/2422) | A processor read while an NMI's delivery was cut short cannot be restored: KVM says it as exception 2 and refuses it | Closed as completed |
| [#2448](https://github.com/boxd-sh/virtax/issues/2448) | A storage server killed while it makes a segment of a log leaves a volume that is never served again | Closed as completed |
| [#2817](https://github.com/boxd-sh/virtax/issues/2817) | vx machine exec --input and vx machine tunnel stand still for good when much data goes both ways | Closed as completed |
| [#2818](https://github.com/boxd-sh/virtax/issues/2818) | A signal never reaches a command that is not reading its input | Closed as completed |
| [#2819](https://github.com/boxd-sh/virtax/issues/2819) | join_again (Python) and joinAgain (TypeScript) lose the end of a command's input, and the command waits for it for good | Closed as completed |
| [#2820](https://github.com/boxd-sh/virtax/issues/2820) | A guest's ethtool -L never returns and holds the rtnl lock: a net's control queue asks for no kick after its first command | Closed as completed |
| [#2821](https://github.com/boxd-sh/virtax/issues/2821) | A disk grown while its storage server restarts keeps its old size in the running machine | Closed as completed |
| [#2822](https://github.com/boxd-sh/virtax/issues/2822) | A save of memory tried again after one failed write starts over in a second set of places, and ends in PoolFull where one set fits | Closed as completed |
| [#2843](https://github.com/boxd-sh/virtax/issues/2843) | A request that the object store timed out, HTTP 408 or S3's 400 RequestTimeout, is taken for a refusal and not asked again | Closed as completed |
| [#2844](https://github.com/boxd-sh/virtax/issues/2844) | At a short pool, a loan with one header that cannot be written leaves the rest of its places held: the reserve drains and the disk stops being pushed | Closed as completed |
| [#2845](https://github.com/boxd-sh/virtax/issues/2845) | The cookies of an HTTP/2 request go on to the machine as several Cookie fields: an app behind an http host can lose the session cookie | Closed as completed |
| [#2846](https://github.com/boxd-sh/virtax/issues/2846) | TypeScript SDK: an exec that is given up answers code 128 and part of the output, as if the command had ended | Closed as completed |
| [#2847](https://github.com/boxd-sh/virtax/issues/2847) | A disk that is grown while it is still made from its image is answered with the new size, and has the image's size once it is made | Closed as completed |
| [#2848](https://github.com/boxd-sh/virtax/issues/2848) | The ingress cuts a download short when the caller stops reading for more than 60 s near its end | Closed as completed |
| [#2849](https://github.com/boxd-sh/virtax/issues/2849) | A memory shrink asked a second time, and again not given up whole by the guest, leaves the record at what was asked and not at what the machine has | Closed as completed |
| [#2850](https://github.com/boxd-sh/virtax/issues/2850) | vx exits 0 and says nothing when its output cannot be written, as on a full disk: vx machine fs read m /srv/dump.sql > dump.sql leaves no whole file | Closed as completed |
| [#2851](https://github.com/boxd-sh/virtax/issues/2851) | TypeScript SDK: a signal that is aborted already is not looked at: the call is made, and a follow or a wait under it does not end | Closed as completed |
| [#2852](https://github.com/boxd-sh/virtax/issues/2852) | ssh -L 5173:localhost:5173 through a gateway is refused when the server in the machine listens on ::1 only | Closed as completed |
| [#2853](https://github.com/boxd-sh/virtax/issues/2853) | A draining worker stays draining when the last machine on it leaves before it ran there, as when its start is given up | Closed as completed |
| [#2854](https://github.com/boxd-sh/virtax/issues/2854) | A host service whose registry does not answer while the worker starts keeps its old image until the worker is started again | Closed as completed |
| [#2855](https://github.com/boxd-sh/virtax/issues/2855) | A machine started from a point, or renamed, loses every other 127.0.0.1 line of its /etc/hosts | Closed as completed |
| [#2856](https://github.com/boxd-sh/virtax/issues/2856) | virtax.worker.cpu.busy counts the time spent running machines twice: a host that is half idle is shown as 67% busy | Closed as completed |
| [#2857](https://github.com/boxd-sh/virtax/issues/2857) | Certificates for example.com and &#42;.example.com that are issued at the same time by dns-01: the first to be proven deletes the other's proof | Closed as completed |
| [#2990](https://github.com/boxd-sh/virtax/issues/2990) | One byte in /etc/passwd that is not UTF-8 hides every user of the machine from exec | Closed as completed |
| [#2991](https://github.com/boxd-sh/virtax/issues/2991) | vx machine fs read --output /dev/null, run as root, replaces /dev/null with a regular file | Closed as completed |
| [#2992](https://github.com/boxd-sh/virtax/issues/2992) | scp -O to a gateway hangs after a file that the client could not read whole | Closed as completed |
| [#2993](https://github.com/boxd-sh/virtax/issues/2993) | scp -O -r of a directory without write permission through a gateway leaves out all that is in it, for a user other than root | Closed as completed |
| [#3022](https://github.com/boxd-sh/virtax/issues/3022) | SFTP through a gateway changes names that are not UTF-8: scp makes one file of two and says nothing, and cannot fetch what it lists | Closed as completed |
| [#3023](https://github.com/boxd-sh/virtax/issues/3023) | A directory that an image's layer removes and makes again keeps the old files on the machine's disk: opaque whiteouts are not kept to | Closed as completed |
| [#3046](https://github.com/boxd-sh/virtax/issues/3046) | A file with two names in an image loses its content on the machine's disk when a later layer removes or replaces one of them | Closed as completed |
| [#3047](https://github.com/boxd-sh/virtax/issues/3047) | An image that replaces a file of a ko image gets no disk, and one that removes a file gets it back: "/app/x" and "app/x" are two files to the layer merge | Closed as completed |
| [#3063](https://github.com/boxd-sh/virtax/issues/3063) | A name server that answers SERVFAIL or REFUSED ends a machine's lookup: the next one of name_servers is never asked | Closed as completed |
| [#3064](https://github.com/boxd-sh/virtax/issues/3064) | A file whose name is near the longest cannot be saved by vx machine fs read --output, nor told to a machine: File name too long | Closed as completed |
| [#3084](https://github.com/boxd-sh/virtax/issues/3084) | TypeScript SDK: a signal aborted just after the call is made is not seen: followed logs and an exec never end, and a move is sent all the same | Closed as completed |
| [#3085](https://github.com/boxd-sh/virtax/issues/3085) | TypeScript SDK: a device given no name takes one that another device was given, so the machine is refused: name-twice | Closed as completed |
| [#3097](https://github.com/boxd-sh/virtax/issues/3097) | vx machine call cannot be stopped with Ctrl-C while the guest service is at work; logs, tunnel, fs read and fs list neither before their answer begins | Closed as completed |
| [#3098](https://github.com/boxd-sh/virtax/issues/3098) | vx machine tunnel --listen: a tunnel that breaks ends the local connection cleanly, so half a download looks whole | Closed as completed |
| [#3114](https://github.com/boxd-sh/virtax/issues/3114) | virtax-install judges each file pool alone, so two that together take a worker's kept room get no warning | Closed as completed |
| [#3115](https://github.com/boxd-sh/virtax/issues/3115) | virtax-install says "Broken pipe" in place of ssh's reason when a host cannot be reached at the install step | Closed as completed |
| [#3123](https://github.com/boxd-sh/virtax/issues/3123) | On a single node, the firewall lines virtax-install gives leave out the console's port, and the API's when it is not 7400 | Closed as completed |
| [#3124](https://github.com/boxd-sh/virtax/issues/3124) | virtax-install takes a single node whose console or API listens on a port the ingress node takes, and it is never reached from outside | Closed as completed |
| [#3132](https://github.com/boxd-sh/virtax/issues/3132) | virtax-install takes one pool name for two NVMe namespaces on two workers, which it refuses for buckets | Closed as completed |
| [#3133](https://github.com/boxd-sh/virtax/issues/3133) | Two pools that are one NVMe namespace or one file are taken, and the cluster hands out the same bytes twice | Closed as completed |
| [#3139](https://github.com/boxd-sh/virtax/issues/3139) | A fabric link whose BFD check failed once carries nothing ever after when the switch comes back without BFD, and is said to be up | Closed as completed |
| [#3154](https://github.com/boxd-sh/virtax/issues/3154) | Python 3.13 and later refuse every certificate of the cluster's own CA: "Missing Authority Key Identifier" | Closed as completed |
| [#3155](https://github.com/boxd-sh/virtax/issues/3155) | An ACME authority that is only busy makes the cluster throw its order away, and order the certificate again | Closed as completed |
| [#3161](https://github.com/boxd-sh/virtax/issues/3161) | A layer download that is cut fails the disk for good as "no such image", where the same cut of a URL is asked again | Closed as completed |
| [#3162](https://github.com/boxd-sh/virtax/issues/3162) | An OpenTelemetry variable that is set and empty stops the worker from starting, telemetry configured or not | Closed as completed |
| [#3181](https://github.com/boxd-sh/virtax/issues/3181) | Every duration is counted in buckets made for milliseconds: the dashboards show a p95 of 4.75 s for calls that take 2 ms | Closed as completed |
| [#3182](https://github.com/boxd-sh/virtax/issues/3182) | A guest service that has not had its config yet when init's library is replaced never gets it | Closed as completed |
| [#3221](https://github.com/boxd-sh/virtax/issues/3221) | A directory an image's layer removes comes back with its old files when a later layer makes it again: `RUN rm -rf /app`, then `COPY . /app` | Closed as completed |
| [#3222](https://github.com/boxd-sh/virtax/issues/3222) | In bash, `vx` completes nothing after a `:` or a `=`: `--label env=`, `--block data=` and `--to MACHINE:` get no answer, and Tab after `--to MACHINE:` types `--` | Closed as completed |
| [#3244](https://github.com/boxd-sh/virtax/issues/3244) | `virtax-install up` hands its own standard input to ssh: in a `while read` loop over cluster files, only the first cluster is installed | Closed as completed |
| [#3245](https://github.com/boxd-sh/virtax/issues/3245) | `vx machine tunnel --listen` out of open files writes some 290,000 warnings a second and takes a whole processor | Closed as completed |
| [#3265](https://github.com/boxd-sh/virtax/issues/3265) | A server that closes the connection before it answers fails the disk for good, as "no such image" or an unreadable URL; so does a name server's SERVFAIL | Open |
| [#3266](https://github.com/boxd-sh/virtax/issues/3266) | A tunnel to a unix socket whose queue is full never ends, and holds a thread of init after the caller has gone: after 520 of them another socket is not reached either | Open |
| [#3293](https://github.com/boxd-sh/virtax/issues/3293) | S3 Express: a session refused with ExpiredToken is asked for again with no pause, some 1,500 times a second | Open |
| [#3294](https://github.com/boxd-sh/virtax/issues/3294) | One SlowDown on the listing at a new bucket pool's first open fails the open, and the storage server's start | Open |
| [#3309](https://github.com/boxd-sh/virtax/issues/3309) | Python SDK, blocking client: a command given by join_again is waited on for good when it is read once more after its call broke | Open |
| [#3310](https://github.com/boxd-sh/virtax/issues/3310) | A host service's helper processes outlive it: every restart of the service leaves one more set running on the worker | Open |
| [#3318](https://github.com/boxd-sh/virtax/issues/3318) | TypeScript SDK and console: a byte-order mark is dropped from a file's text, a listed name and a shown path | Open |

</details>

### Four that the proofs met

The proofs met four faults that are in virtax itself. All were reported, and virtax fixed all four in 0.1.24, of 27 December 2026. [docs/found.md](docs/found.md) has the lines of code and the runs, and [evidence/found](evidence/found) what a terminal showed of each.

| Fault | When it shows | What was done here | Reported |
| --- | --- | --- | --- |
| **An interrupt raised by an eventfd while its vector is masked is lost.** The device can then stay silent | When a guest moves interrupts, as it does when a processor is taken away. It needs no death | [A patch](https://github.com/LSUDOKO/nine-lives/blob/v0.2.0/patches/0004-Raise-an-interrupt-that-came-while-its-vector-was-ma.patch) of v0.2.0, with a unit test that fails without it. It is gone since, for virtax has its own | [#2419](https://github.com/boxd-sh/virtax/issues/2419): **confirmed by virtax**, for the net's data queues and every disk, on x86-64 and arm64. **Fixed in 0.1.24** |
| **An NMI that KVM says as an exception cannot be set again**: `EINVAL` | On Intel under Hyper-V, when a processor's state is read at an NMI that was cut short | [A patch](https://github.com/LSUDOKO/nine-lives/blob/v0.2.0/patches/0005-Take-back-an-NMI-that-KVM-says-as-an-exception.patch) of v0.2.0, with a unit test. It is gone since | [#2422](https://github.com/boxd-sh/virtax/issues/2422): **confirmed by virtax** against KVM's own code. A hibernation saved at such a moment could not be carried on either. **Fixed in 0.1.24** |
| **A dead monitor's storage session can delete the socket of the next one** | When a machine starts again within milliseconds of its monitor's death | A new monitor waits until the old socket is gone. [`upstream/`](upstream) has a mend for the storage server itself, with a test that fails without it | [#2421](https://github.com/boxd-sh/virtax/issues/2421): **fixed in 0.1.24**. Deleting the old socket and binding the new one are now ordered by one lock |
| **A storage server that is killed while it makes a file of a log leaves a volume that is never served again** | When the storage server dies between two calls. It needs no monitor to die | Nothing here builds the storage server. [`upstream/`](upstream) has a mend for it with tests. Until 0.1.24 the proof gave such a file its length by hand | [#2448](https://github.com/boxd-sh/virtax/issues/2448): **confirmed by virtax** with a test of its own and **fixed in 0.1.24**: a log cut short reads as its end, and a volume that is stuck already is served again. Going through the engine's other steps, virtax mended two more windows of the same kind |

<details>
<summary><b>What a terminal showed of each</b></summary>
<br>
<p align="center">
  <img src="docs/media/found/found-masked.png" alt="The test of the masked interrupt on KVM: FAILED with 'the interrupt was lost' on virtax 0.1.23 as it is, ok with the mend" width="100%">
  <br><sub>The masked interrupt: the test on KVM, without the mend and with it. <a href="evidence/found/masked-before.txt">Text</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-nmi.png" alt="prove/kills: the machine did not come back from kill 43, and the monitor's log says processor 0: Invalid argument" width="100%">
  <br><sub>The NMI: KVM refuses a state that it gave. <a href="evidence/found/nmi.txt">Text</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-session.png" alt="prove/kills: 100 of 100 kills survived, half within 11.3 ms, the longest 5195.58 ms, and FAIL at no monitor hung" width="100%">
  <br><sub>The session: three takeovers of a hundred waited five seconds for a socket that the old session had deleted. <a href="evidence/found/session.txt">Text</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-session-mend.png" alt="cargo test of the storage server: the test FAILED with 'the second session is reached at its socket: No such file or directory' on virtax 0.1.23 as it is, and passes with the mend" width="100%">
  <br><sub>The mend that is offered for it in <a href="upstream">upstream/</a>: its test without it and with it. <a href="evidence/found/session-mend-before.txt">Before</a>, <a href="evidence/found/session-mend-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-segment.png" alt="prove/kills --target storage: 60 of 60 kills survived, every block right, but the disk did not go on after the last kill; the storage server says 21 times that the volume cannot be served" width="100%">
  <br><sub>The storage server: the volume is refused for good. <a href="evidence/found/segment.txt">Text</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-segment-mend.png" alt="cargo test of the storage engine: three tests FAILED with 'reading layer v-0 locally ... failed to fill whole buffer' on virtax 0.1.23 as it is, and all pass with the mend" width="100%">
  <br><sub>The mend that is offered for it in <a href="upstream">upstream/</a>: its tests without it and with it. <a href="evidence/found/segment-mend-before.txt">Before</a>, <a href="evidence/found/segment-mend-after.txt">after</a></sub>
</p>
</details>

For the first one, `prove/shrink` resized machines and killed nothing. With virtax's own monitor one machine of 16 gave no answer for 15 seconds in its 24th round, which fits the fault. With the patch it was none of 16. One against none is too few to prove it, so the unit test shows it directly.

### Six more, found by reading

These six were not met by the proofs. They were found by reading virtax's code, on its main branch of 28 December 2026 (28426232), and the same code is in 0.1.25. Each has a test that fails there and passes with the mend. No test ran on a real cluster, and each report says what was a stand-in. They are not faults of machines that die, so Nine Lives does not carry these mends.

| Fault | Where | What it was shown on | Mend | Reported |
| --- | --- | --- | --- | --- |
| **`vx machine exec --input` and `vx machine tunnel` stand still for good when much data goes both ways** | `cli/src/inside.rs`: while standard input waits for room to send, nothing takes the output or the signals | the real `vx`, against a stand-in for the control node | [0003](upstream/0003-vx-takes-what-a-command-or-a-tunnel-sends-while-its-.patch) | [#2817](https://github.com/boxd-sh/virtax/issues/2817) |
| **A signal never reaches a command that is not reading its input** | `guest/init/src/exec.rs`: the signal waits in one queue behind the input | virtax's init, run on a laptop | [0004](upstream/0004-A-signal-reaches-a-command-that-leaves-its-input-unr.patch) | [#2818](https://github.com/boxd-sh/virtax/issues/2818) |
| **`join_again` and `joinAgain` lose the end of a command's input, and the command waits for good** | `inside.py` of the Python SDK and `machines.ts` of the TypeScript one: the bytes are kept, and not that the input was ended | both SDKs, against a stand-in for the control node | [0005](upstream/0005-A-join-again-types-the-end-that-was-typed-so-a-comma.patch) | [#2819](https://github.com/boxd-sh/virtax/issues/2819) |
| **A guest's `ethtool -L` never returns, and holds the lock that every change of a net needs** | `worker/vmm/src/vm/virtio/net.rs`: the control queue asks for no kick after its first command | a real guest on virtax's monitor | [0006](upstream/0006-A-net-s-control-queue-asks-its-driver-to-kick-for-ea.patch) | [#2820](https://github.com/boxd-sh/virtax/issues/2820) |
| **A disk grown while its storage server restarts keeps its old size in the running machine** | `worker/vmm/src/vm/virtio/vhost_user.rs`: the new size is read as the link comes back, and the guest is not told | a real guest on virtax's monitor, with a stand-in for the storage server | [0007](upstream/0007-A-disk-that-grew-while-its-storage-server-was-away-i.patch) | [#2821](https://github.com/boxd-sh/virtax/issues/2821) |
| **A save of memory tried again after one failed write starts over in a second set of places** | `worker/storage/src/engine/memory.rs`: the list of places the layer holds is read once, before the first try | virtax's storage engine, with a pool that refuses one write | [0008](upstream/0008-A-save-tried-again-goes-on-in-the-places-its-first-t.patch) | [#2822](https://github.com/boxd-sh/virtax/issues/2822) |

<details>
<summary><b>What a terminal showed of each</b></summary>
<br>
<p align="center">
  <img src="docs/media/found/found-both-ways.png" alt="A terminal: the test for #2817 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2817, without the mend and with it. <a href="evidence/found/both-ways-before.txt">Before</a>, <a href="evidence/found/both-ways-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-signal.png" alt="A terminal: the test for #2818 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2818, without the mend and with it. <a href="evidence/found/signal-before.txt">Before</a>, <a href="evidence/found/signal-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-join-again.png" alt="A terminal: the test for #2819 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2819, without the mend and with it. <a href="evidence/found/join-again-before.txt">Before</a>, <a href="evidence/found/join-again-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-channels.png" alt="A terminal: the test for #2820 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2820, without the mend and with it. <a href="evidence/found/channels-before.txt">Before</a>, <a href="evidence/found/channels-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-grown.png" alt="A terminal: the test for #2821 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2821, without the mend and with it. <a href="evidence/found/grown-before.txt">Before</a>, <a href="evidence/found/grown-after.txt">after</a></sub>
</p>
<p align="center">
  <img src="docs/media/found/found-save.png" alt="A terminal: the test for #2822 fails on virtax's main as it is and passes with the mend" width="100%">
  <br><sub>#2822, without the mend and with it. <a href="evidence/found/save-before.txt">Before</a>, <a href="evidence/found/save-after.txt">after</a></sub>
</p>
</details>

## Runs that failed, and what they mended

The committed runs hold more than 45,000 kills of the patched monitor and its keepers. Four machines were lost, one left its client without answers, and one miscounted its lives. All but one of these are mended. The silent keeper of the run `torn` is likely mended: what it waited for is inferred, and nobody saw it.

| Run | What went wrong | What changed |
| --- | --- | --- |
| [second](evidence/2026-12-27-second) | Each life left 38 descriptors to the next. Only half of the standstills were within 66.9 ms | Descriptors are closed, and assets are no longer hashed while the machine stands still |
| [third](evidence/2026-12-27-third) | 3 of 100 kills took five seconds | The race over the storage socket is waited out |
| [fifth](evidence/2026-12-27-fifth) | **A machine was lost at kill 43 of the mixed run** | The NMI that KVM would not take back is mended |
| [sixth](evidence/2026-12-27-sixth) | Two shapes failed: a device fell silent | The interrupt lost while masked is mended |
| [thousand](evidence/2026-12-27-thousand) | All 3,000 survived, but the client had stopped asking before the last 136 kills | The client now asks until the last kill is over |
| [forgot](evidence/2026-12-27-forgot) | The count of lives fell by 64 at kill 604. The machine itself lived on | The list of deaths is handed over before the machine is |
| [clock](evidence/2026-12-27-clock) | Nothing, and v0.1.1 was released with it. Reading the code again showed two holes that no kill had hit: a part of the journal written eight times in one exit forgot the other processors, and a crash waited for its core dump | Patches 0005 and 0006, and `prove/points` to look between the stores |
| [places](evidence/2026-12-27-places) | **A machine was lost at a panic right after it had changed hands.** A review of the code found that a machine's state could be taken while its disk was still to come | A monitor that fails there ends, and the next one takes over. No state is taken without the disk |
| [crashes](evidence/2026-12-27-crashes) | Nothing | v0.2.0 was released with it, for virtax 0.1.23 |
| [moved](evidence/2026-12-28-moved) | Nothing. In moving to virtax 0.1.25 a test showed that an interrupt raised on a masked vector as its monitor died would now be lost: our own mend of #2419 had covered that by raising one too many, and virtax's mend is exact | Patch 0010. The results on this page |
| [held](evidence/2027-01-01-held) | **A machine was lost at the third kill of the run that kills the keeper at its work.** The proof had killed nine monitors in a row within 250 ms each, the bound under [Limits](#operating-conditions). Killed for want of memory, the machines went on, but systemd stops a service of which a process is killed so, and with the worker gone the proof could ask nothing more | The proof kills the keeper and not one young monitor after the other. Killed for want of memory, monitor and keeper are in a control group of their own |
| [upgrade](https://github.com/LSUDOKO/nine-lives/actions/runs/53109849305) | The upgrade from v0.2.0 was refused before it began: virtax's connection into the first machine had timed out, still under the old monitor. The cause is not known. It passed in the run before with the same tools | Nothing yet |
| [clocks](evidence/2027-01-01-clocks) | All 100 machines lived on, but the proof could not match its kills to the client's slow answers: one server's clock of the day had jumped by 0.29 s during the run | The proof goes by clocks that nobody sets |
| [outside](evidence/2027-01-01-outside) | After a kill of every process, two machines went on outside their control group: systemd may take it away before the new keeper is in it. In the same run a check in a guest took 10.8 s after a renewal, over its limit, and the renewal stopped there, most likely for the slow disk of the run `slow disk` below | The keeper makes the group again, and the proof looks at the group and its limits after each round |
| [main, first try](https://github.com/LSUDOKO/nine-lives/actions/runs/52099097519/attempts/1) | **The job that kills the storage server with the monitor never ended.** Its runner stopped answering during the proof and left no log, so the cause is not known: it may be GitHub's, or the kills may have hung the host. The same job ran again and passed in four minutes, as it had in the five runs before it | The commands of that proof have a limit now, and so has its step, so that a proof that hangs fails and leaves its logs |
| [torn](evidence/2027-01-01-torn-timeout) | The keeper is killed at its work, again and again. **In one run two monitors had the machine at once, and its client timed out** after 293 s. In another a keeper fell silent at kill 63 and the machine did not come back | Patch 0012: one new monitor at a time, and a keeper that never writes to the log, whose lock a killed thread may have left held. That this was the silent keeper's trouble is an inference. The proof now says what each process waits on if it happens again |
| [one at a time](evidence/2027-01-01-one-at-a-time/#what-these-rounds-showed-later) | Nothing was lost in these 12,400 rounds, but 19 times a new monitor ended at once and a second one had to be started. In a later run that **took 2 s**. Patch 0012 as it was then closed a descriptor by its number, which the kernel had taken back and given to the file with the machine's state | The patch closes nothing there, and its test holds a file under such a number |
| [slow disk](evidence/2027-01-01-slow-disk), and [on the real server](docs/real-server.md#the-two-runs-that-failed-first) | Nothing was lost. `prove/renew` has each machine make a synced write after its renewal, within 10 s, while all of them write as fast as they can. The server's disk took 10.9 s and 18.4 s for one, and 9.7 s for one in a machine that was not renewed yet. The renewals stopped there, as they are to. The machines had stood still for 30.2 and 13.4 ms | The proof allows 60 s, and still says what each took |

[evidence/README.md](evidence/README.md) tells of all of them.

## Operating conditions

What ends a machine still:

- **Monitor and keeper killed in the same instant, without [the kernel module](#when-nobody-is-left).** So also the kernel's out-of-memory killer, which kills all that share a memory.
- **The host's kernel, and its hardware.** A server that crashes takes its machines with it, unless [another one stands by](#when-the-whole-server-is-lost) for a machine that asks for it, [under conditions of its own](docs/lost-server.md#operating-conditions).
- **Nine monitors in a row that live less than 250 ms each.** Then the machine itself is what kills them.
- **A death while the machine is being made or restarts itself.** It does not run at that moment.

What a machine loses at a death: open connections over vsock, such as `vx machine exec` (not [`tools/exec`](#a-command-that-goes-on)), and console output that was not passed on yet. An order that was under way, such as a resize, may have to be given again.

A guest that can crash its monitor gets a new one each time, so it may try more often than on stock virtax. Only x86-64 is supported.

**Under heavy load a client waits longer than the machine stands still.** Where each answer had to read 128 MiB, with two processors busy and a disk writing, the worst answer after a death took 290 to 472 ms in four runs, though the machine itself stood still for 18 to 42 ms. [Ways to shorten it](docs/continuity.md#heavy-client-latency) helped on some servers and not on others, so none is on by default. Match the server to the [monitor build](#which-build-should-i-use).

## Prior work

What was read for this, and how each differs. Every title was checked at the link on 27 December 2026.

**A hypervisor or monitor that fails under its machines**

| Work | What it does | How Nine Lives differs |
| --- | --- | --- |
| Le and Tamir, [ReHype: Enabling VM Survival Across Hypervisor Failures](https://web.cs.ucla.edu/~tamir/papers/vee11.pdf), VEE 2011 | Boots a failed Xen again under its running machines | It recovers the hypervisor in the kernel's place. Here the kernel and KVM are well, and a process is replaced |
| Zhou and Tamir, [Fast Hypervisor Recovery Without Reboot](http://web.cs.ucla.edu/~tamir/papers/dsn18.pdf), DSN 2018 | Sets Xen back to a quiet state without booting it | The same layer as ReHype |
| Depoutovitch and Stumm, [Otherworld: Giving Applications a Chance to Survive OS Kernel Crashes](https://www.eecg.toronto.edu/~stumm/Papers/Depoutovitch-EuroSys10.pdf), EuroSys 2010 | Boots a second kernel after a crash and gives the processes back to it | The same thought one layer down: a helper that outlives the failure reads the state out and hands it on |
| Cully et al., [Remus: High Availability via Asynchronous Virtual Machine Replication](https://www.usenix.org/conference/nsdi-08/remus-high-availability-asynchronous-virtual-machine-replication), NSDI 2008 | Keeps a copy of the machine on a second host | It survives the loss of a host, at the price of a second host. On one server Nine Lives needs none. Its [part for two servers](#when-the-whole-server-is-lost) holds the output back as Remus does, and is virtax's own live move, layered disks and cluster log for the rest |

**A new build under running machines**

| Work | What it does | How Nine Lives differs |
| --- | --- | --- |
| Zhang et al., [Fast and Scalable VMM Live Upgrade in Large Cloud Infrastructure](https://doi.org/10.1145/3297858.3304034) (Orthus), ASPLOS 2019 | Moves machines to a new KVM module and QEMU on the same host | The old QEMU saves its state. Here the old monitor may be dead |
| QEMU, [CheckPoint and Restart](https://www.qemu.org/docs/master/devel/migration/CPR.html) | `cpr-exec` starts a new QEMU in the place of the old one and keeps the memory | So a new build by `exec` is not new. The old QEMU has to be alive to save its state |
| Cloud Hypervisor, [Live Migration](https://github.com/cloud-hypervisor/cloud-hypervisor/blob/main/docs/live_migration.md) | Moves a machine to another process on the same host over a socket | The process it leaves takes part |
| Russinovich et al., [Virtual machine preserving host updates for zero day patching in public cloud](https://doi.org/10.1145/3447786.3456232), EuroSys 2021 | Keeps machines across a planned soft reboot of the host | Planned, and for the host's kernel |
| Doddamani et al., [Fast and Live Hypervisor Replacement](https://kartikgopalan.github.io/publications/doddamani19fast.pdf), VEE 2019, and Dinh Ngoc et al., [Mitigating vulnerability windows with hypervisor transplant](https://anr.hal.science/hal-03183856/), EuroSys 2021 | Put another hypervisor under running machines | Planned as well |
| Linux, [Live Update Orchestrator](https://kernel.org/doc/html/latest/core-api/liveupdate.html) | Keeps chosen resources across a planned `kexec` | It replaces the kernel under a monitor that prepared for it |

**Carrying on with what was in flight**

| Work | What it does | How Nine Lives differs |
| --- | --- | --- |
| Swift et al., [Recovering Device Drivers](https://www.usenix.org/legacy/event/osdi04/tech/swift/swift_html/), OSDI 2004 | A shadow of a driver logs its requests and plays them to a driver that is started again | The paper says that it cannot promise exactly once. The journal here names the exit that each page was written for, so a write is made once |
| QEMU, [Vhost-user Protocol](https://www.qemu.org/docs/master/interop/vhost-user.html), inflight I/O tracking | A shared buffer lets a device backend that crashed take up its requests again | The other half: there the backend dies and the monitor lives. virtax's storage server and this patch use both halves |
| Linux, [ublk](https://docs.kernel.org/block/ublk.html), user recovery | Gives requests again to a server that is started anew | Only for backends that bear a write twice |
| Candea and Fox, [Crash-Only Software](https://www.usenix.org/conference/hotos-ix/crash-only-software), HotOS 2003, and Candea et al., [Microreboot](https://www.usenix.org/conference/osdi-04/microreboot%E2%80%94-technique-cheap-recovery), OSDI 2004 | Stop by a crash, start by recovery, and make that cheap enough to do often | The thought behind `ninelives renew`: a new build comes in by the same road as a death |

I found no published work that brings a userspace monitor back in place after it died without warning, with the machine whole, nor one that journals what virtio devices were told across the monitor's own death. That is a search of some hours and no proof that there is none.

virtax did the larger part of the work. Its storage server is a process of its own, guest memory has a name in the kernel, and machines can be moved in a versioned format. Nine Lives stands on all three.

## The paper and the deck

<table>
<tr>
<td width="34%"><a href="docs/paper/nine-lives.pdf"><img src="docs/media/paper-front.png" alt="First page of the paper: Nine Lives, a virtual machine that outlives its monitor, with its abstract and four numbers"></a></td>
<td width="66%"><a href="docs/paper/nine-lives-deck.pdf"><img src="docs/media/deck-slides.jpg" alt="Six slides of the deck: the title, the numbers, what is left of a machine, the write in the middle, the standstill of each kind of death, and the faults found in virtax"></a></td>
</tr>
<tr>
<td><sub><b><a href="docs/paper/nine-lives.pdf">The paper</a></b>, ten pages: the design, the proofs, the faults found, the limits and prior work.</sub></td>
<td><sub><b>The deck</b>, 17 slides with notes: <a href="docs/paper/nine-lives-deck.pptx">PowerPoint</a> or <a href="docs/paper/nine-lives-deck.pdf">PDF</a>.</sub></td>
</tr>
</table>

Both say what this page says, and their charts are drawn from the same committed runs by [`docs/paper/build.py`](docs/paper/build.py).

## Run the proofs yourself

On GitHub, fork this repository and start the [prove workflow](.github/workflows/prove.yml). It takes the number of kills. On a server:

```sh
tools/one-server                      # A cluster of one.
. ~/virtax/env
tools/build                           # out/virtax-vmm from virtax's source and the patches.
sudo ./ninelives install out/virtax-vmm # And the kernel module.
sudo -E env "PATH=$PATH" python3 prove/kills --kills 1000 --target mixed
sudo -E env "PATH=$PATH" python3 prove/kills --kills 100 --target group
sudo -E env "PATH=$PATH" python3 prove/everything
sudo -E env "PATH=$PATH" python3 prove/shapes
sudo -E env "PATH=$PATH" python3 prove/points      # With out/virtax-vmm.points installed.
sudo -E env "PATH=$PATH" prove/stream              # With virtax's Python package.
sudo -E env "PATH=$PATH" python3 prove/cost out/virtax-vmm
```

`--target` takes `monitor`, `keeper`, `heir` (the new monitor at its work), `young` (within 3 ms of having the machine), `mixed` (one of those four each time), `crash`, `storage`, `both`, and with the module also `group`, `oom` and `torn`. Each proof exits with 1 if a machine lost anything.

## The website

[nine-lives.adoranto737.workers.dev](https://nine-lives.adoranto737.workers.dev) shows one kill step by step in 3D, and replays the real runs next to a stock machine.

<table>
<tr>
<td width="50%"><a href="https://nine-lives.adoranto737.workers.dev"><img src="docs/media/site-home.jpg" alt="Home page: Kill it. It goes on. An open server with its machine, monitor, keeper and next monitor named, and a laptop connected to it"></a><br><sub><b>Home.</b> The button kills the monitor.</sub></td>
<td width="50%"><a href="https://nine-lives.adoranto737.workers.dev"><img src="docs/media/site-step.jpg" alt="Home page, one step of the kill: a new monitor starts, the keeper hands the machine over, and the client is still connected"></a><br><sub><b>One kill, step by step.</b></sub></td>
</tr>
<tr>
<td width="50%"><a href="https://nine-lives.adoranto737.workers.dev/runs"><img src="docs/media/site-runs.jpg" alt="The replay: the stock machine is lost at 1.2 s, the other is running and was killed 13 times"></a><br><sub><b>Watch it die.</b> Stock is lost at 1.2 s; the other was killed 13 times by then and answers.</sub></td>
<td width="50%"><a href="https://nine-lives.adoranto737.workers.dev/how"><img src="docs/media/site-how.jpg" alt="How it works: what is left after kill -9. Only the monitor is gone"></a><br><sub><b>What is left after <code>kill -9</code>.</b></sub></td>
</tr>
</table>

## The repository

| Path | What is there |
| --- | --- |
| [`patches/`](patches) | The change to virtax, as twenty-two commits. The first twelve, for one server, are on the branch `nine-lives` of [a fork](https://github.com/LSUDOKO/virtax). 0013 is the watchdog. 0014 to 0022, for two servers, are on `nine-lives-twin` |
| [`kernel/`](kernel) | The kernel module, under GPL-2.0 |
| [`ninelives`](ninelives) | The operator's tool |
| [`try`](try) | The whole thing on an empty server |
| [`tools/`](tools) | Builds the monitor from virtax's source; installs virtax on one server; `tools/exec` |
| [`prove/`](prove) | The proofs |
| [`evidence/`](evidence) | What they showed: JSON, console output, recordings |
| [`docs/`](docs) | [Design](docs/design.md), [the real server](docs/real-server.md), [the lost server](docs/lost-server.md), [decisions](docs/decisions.md), [faults found](docs/found.md), the pictures of this page with [the script that draws them](docs/media/src/make.py), and [the paper and the deck](docs/paper) |
| [`experiments/`](experiments), [`model/`](model) | [Beyond one server](#beyond-one-server-experiments): the code, and the rules in TLA+. Nothing here is installed by `ninelives` |
| [`site/`](site), [`brand/`](brand) | The website, and the marks |

<details>
<summary><b>The first twelve commits, for one server</b></summary>
<br>

| Patch | Lines | What it does |
| --- | ---: | --- |
| [0001](patches/0001-Serve-on-a-listener-that-listens-already.patch) | +25 −1 | Serves on a listener that listens already, so the worker's socket outlives a monitor |
| [0002](patches/0002-Say-a-machine-s-fittings-as-they-are-ordered.patch) | +56 −0 | Says what a machine was ordered with, so the next monitor can order it again |
| [0003](patches/0003-Read-a-processor-s-state-without-a-word-of-it.patch) | +25 −9 | Reads a processor's state without a line in the log, for the keeper may not log |
| [0004](patches/0004-A-machine-outlives-its-monitor.patch) | +2,955 −76 | The keeper, the journal and the new monitor |
| [0005](patches/0005-Give-each-processor-one-place-in-a-page-of-the-journ.patch) | +60 −14 | Gives each processor one place in a page of the journal, however often the page is written in one exit |
| [0006](patches/0006-End-a-monitor-that-crashes-at-once-and-say-where-it-.patch) | +281 −2 | Makes a crash end the monitor at once, without a core dump, and says where it was |
| [0007](patches/0007-Do-not-give-a-device-the-write-that-crashes-its-moni.patch) | +102 −8 | Leaves out the write that crashes its monitor |
| [0008](patches/0008-Let-a-machine-run-before-its-disks-are-joined.patch) | +348 −32 | Lets the machine run before its disks are joined |
| [0009](patches/0009-Have-a-monitor-die-at-a-place-that-a-proof-names.patch) | +285 −1 | The 26 places and the counting device, only in the build for the proof |
| [0010](patches/0010-Raise-a-vector-that-was-masked-as-its-monitor-died.patch) | +30 −2 | Raises again what was raised on a masked vector as the monitor died |
| [0011](patches/0011-Have-a-machine-outlive-keeper-and-monitor-killed-at-.patch) | +501 −13 | Begins as a keeper where the kernel module made the process, and goes on with what a killed keeper left half done |
| [0012](patches/0012-Have-one-new-monitor-at-a-time.patch) | +147 −11 | Ends the new monitor that a killed keeper started, and waits until it is gone, before another is started. Keeps a keeper from the log of the dead monitor |

</details>

## Releases

| Release | What is in it |
| --- | --- |
| [**v0.5.1**](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.5.1), the latest | For virtax 0.1.30. A busy machine that is stood by for has much more of its processor, its rounds leave no line in the log, and one that comes late is said |
| [v0.5.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.5.0) | For virtax 0.1.30. With a second server that stands by, a machine [outlives its server](#when-the-whole-server-is-lost): `virtax-worker`, `ninelives standby` and `ninelives guard`. A monitor that hangs is found and replaced where [the watchdog](WATCHDOG.md) is turned on |
| [v0.4.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.4.0) | For virtax 0.1.30. With [the kernel module](#when-nobody-is-left) a machine outlives a kill of everything that virtax runs. No two new monitors at once, and a keeper that waits for no log. Its own `ninelives` loads the module with `hold`; that of `main` does it with `install` |
| [v0.3.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.3.0) | For virtax 0.1.25. Two patches are gone, as virtax fixed what they mended, and a machine that is paused as its monitor dies does not count the pause. `ninelives install` refuses a build for another release |
| [v0.2.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.2.0) | For virtax 0.1.23. Crashes, writes that crash a monitor, disks that follow their machine, the 26 places, and `tools/exec` |
| [v0.1.1](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.1.1) | For virtax 0.1.22. The list of deaths is safe from a kill right after the takeover, and the standstill is counted from the kill |
| [v0.1.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.1.0) | The first one |

Each has `virtax-vmm` for x86-64 Linux, the tool, `SHA256SUMS` and the licences. CI builds them. The monitor of v0.4.0 is the very file that [its run](https://github.com/LSUDOKO/nine-lives/actions/runs/53139622918) built and that went through the 9,100 deaths and [the real server](#on-a-real-server).

## Licence

The patches are under virtax's own licences: PolyForm Noncommercial 1.0.0 with the Virtax Small Company Exception, and Apache-2.0 for the part that virtax has under it. [NOTICE.md](NOTICE.md) says which is which.

Nine Lives was made for the [virtax holiday hackathon](https://virtax.dev/hackathon), from 27 December 2026 on. It is not part of virtax and not made by boxd.
