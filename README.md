<p align="center">
  <a href="https://nine-lives.adoranto737.workers.dev"><img src="docs/media/hero.jpg" alt="Nine Lives. Crash it, freeze it, replace it, lose its server: the machine goes on. 25,015 forced deaths survived. 16.7 ms median standstill. 501 of 501 machines back after all of virtax was killed. 17 of 17 server losses and kills survived on AWS." width="100%"></a>
</p>

<p align="center">
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/prove.yml"><img alt="Proofs on main" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/prove.yml?branch=main&style=for-the-badge&label=proofs&labelColor=130b09"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/try.yml"><img alt="./try on an empty server" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/try.yml?style=for-the-badge&label=./try&labelColor=130b09"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/LSUDOKO/nine-lives?style=for-the-badge&color=ff5a36&labelColor=130b09"></a>
</p>

<p align="center">
  <a href="https://youtu.be/SHLo--h-PN4">Film, 2:45</a> ·
  <a href="https://nine-lives.adoranto737.workers.dev">Website</a> ·
  <a href="#try-it">Try it</a> ·
  <a href="docs/design.md">Design</a> ·
  <a href="evidence">Raw evidence</a> ·
  <a href="REFERENCE.md">Full reference</a> ·
  <a href="https://github.com/LSUDOKO/virtax">The change, as a fork of virtax</a>
</p>

# Nine Lives: a virtax machine outlives its monitor, all of virtax, and its server

On stock virtax a running machine is gone when its monitor (`virtax-vmm`) dies, and when its server is lost. Nine Lives changes virtax's monitor, worker and storage server, and adds a small kernel module, so that **the same running machine goes on: same memory, same boot, same disks, same open TCP connections.** Nothing in the guest is changed and no application has to know.

| What is done to a machine at work | What came of it | Check it |
| --- | --- | --- |
| Its monitor is killed or crashes, also with all that guards it | **9,100 of 9,100** deaths survived in public CI. After a plain kill it stood still for 16.7 ms in the median | [data](evidence/2027-01-01-thousand-0.1.30) |
| The same on bare metal: 48 processors, no hypervisor under it | **15,915 of 15,915** | [data](evidence/2027-01-01-real-server) |
| Every process of virtax is killed at once, under **501 machines** | 3 rounds, all 501 ran again within 1.2 s each time | [data](docs/real-server.md) |
| Its monitor hangs and does not die | **100 of 100** found, ended and replaced. Noticed after 1.48 s in half of them | [data](evidence/2027-01-02-watchdog) |
| The monitor is replaced by a new build, a broken build, and back | 3 PostgreSQL sessions with transactions open: all 15 committed, longest pause 16.5 ms | [data](evidence/2027-01-01-bank) |
| **Its server is reset, panics or is cut off**, with a second one standing by | **17 of 17** turns on AWS, 127,677 answers in order, none wrong, every one on the disk | [data](evidence/2027-01-02-lost-server) |
| Its server is terminated for good, in the middle of a connection | The client waited 4.0 s and went on over the same connection | [data](evidence/2027-01-02-lost-server/terminated.json) |
| Three workers are lost one after the other under PostgreSQL, each a server of its own in all but kernel and disk pool ¹ | 10 trials: 480 of 480 open transactions committed on their first connections, 394,680 write receipts matched | [data](evidence/2027-01-02-encoding) |
| The same while one bit is flipped in one of 200 packets between them ¹ | 10 trials: 480 of 480 transactions again, and 274,196 of 274,196 rows | [data](evidence/2027-01-02-damaged-links) |

¹ Network namespaces on one GitHub runner, each with a worker, a storage server and monitors of its own. Each loss kills all of them and takes the network away.

The kills in the first three rows were done to the monitor of v0.4.0. On v0.5.0 the same series ran again with up to 100 deaths of each kind, and all of them were survived.

<p align="center">
  <img src="docs/media/all.gif" alt="A real terminal: one line ends every process of virtax on the server, and the client's connection goes on" width="100%">
  <br><sub><b>A real terminal, in real time.</b> One line kills the worker, the storage server, the control node, the ingress, two monitors and two keepers. The machine stood still for 28.8 ms and its connection went on.</sub>
</p>

<p align="center">
  <a href="https://youtu.be/SHLo--h-PN4"><img src="docs/media/film.jpg" alt="The film of Nine Lives on YouTube. A module with a dead, smoking lamp stands beside a smaller one that still glows. Killed. Still running. Same machine, same connection." width="100%"></a>
  <br><sub><b><a href="https://youtu.be/SHLo--h-PN4">The film, 2 min 45 s.</a></b> The kill in it is a real recording: 22.2 ms, over one connection. It was made for v0.4.0, when the part for two servers was still a branch of its own.</sub>
</p>

## What it does with virtax

<p align="center">
  <img src="docs/media/how-steps.jpg" alt="Four pictures of one server. 1: a machine at work with its monitor lit. 2: the monitor dies. 3: the keeper holds the machine. 4: a new monitor takes it." width="100%">
</p>

It is not a tool beside virtax. It is twenty patches inside virtax 0.1.30, and a new owner always comes in by virtax's own road.

| Part of virtax | What changed in it |
| --- | --- |
| **Monitor** `virtax-vmm` | A keeper process, a journal of what each device was told, a hand-over that ends in virtax's own `prepare` and `restore`, a watchdog |
| **Worker** `virtax-worker` | A live move that never ends: another worker holds the machine as it was at its last round, and takes it when this one is lost |
| **Storage server** | A mark in each layered disk's log for every round, and a record of who stood by, so that a server that comes back does not trust its stale copy |
| **Cluster log** | Nothing new: virtax's own log decides which worker has the machine. No clock does |
| **Kernel** | [`ninelives.c`](kernel/ninelives.c) beside virtax's module. It holds memory and descriptors when every process that had them is dead. Works with Secure Boot |
| **Operator** | [`ninelives`](ninelives): `install`, `renew` a build under running machines, `standby`, `guard`, `undo` |

It works with what virtax does to a machine: pause, resize, disks and nets that come and go, points, hibernation, restart. A monitor was killed in the middle of [fifteen such moments](REFERENCE.md#fifteen-shapes-of-a-machine), and all fifteen came out right.

**And for virtax.** Proving this found 63 faults in virtax itself. [Its maintainer confirmed or fixed every one](#what-it-gave-back-to-virtax-63-faults-found-56-fixed), and 56 are fixed in virtax 0.1.24 to 0.1.30.

## What it gave back to virtax: 63 faults found, 56 fixed

Killing virtax many thousands of times, and reading its code to see why it broke, found **63 faults in virtax itself**. Each was reported with the lines it is in, a test that fails and a mend. Virtax's maintainer confirmed or fixed **every one of them**: 56 are fixed in six releases, and the 7 newest are confirmed and open.

| Virtax release | Faults from these reports fixed in it |
| --- | ---: |
| [0.1.24](https://github.com/boxd-sh/virtax/releases/tag/v0.1.24) | 4 |
| [0.1.26](https://github.com/boxd-sh/virtax/releases/tag/v0.1.26) | 21 |
| [0.1.27](https://github.com/boxd-sh/virtax/releases/tag/v0.1.27) | 8 |
| [0.1.28](https://github.com/boxd-sh/virtax/releases/tag/v0.1.28) | 12 |
| [0.1.29](https://github.com/boxd-sh/virtax/releases/tag/v0.1.29) | 3 |
| [0.1.30](https://github.com/boxd-sh/virtax/releases/tag/v0.1.30) | 8 |
| Confirmed, still open | 7 |
| **All** | **63** |

Some that matter most to somebody who runs virtax:

| What went wrong | Where | Report | Fixed in |
| --- | --- | --- | --- |
| An interrupt that comes while its vector is masked is lost, and a disk or a net can stay silent | Monitor | [#2419](https://github.com/boxd-sh/virtax/issues/2419) | 0.1.24 |
| A processor saved in the middle of an NMI cannot be restored | Monitor, KVM | [#2422](https://github.com/boxd-sh/virtax/issues/2422) | 0.1.24 |
| A storage server killed at the wrong moment leaves a volume that is never served again | Storage server | [#2448](https://github.com/boxd-sh/virtax/issues/2448) | 0.1.24 |
| A dead monitor's session deletes the socket of the next one | Storage server | [#2421](https://github.com/boxd-sh/virtax/issues/2421) | 0.1.24 |
| A command or a tunnel stands still for good when much data goes both ways | `vx` | [#2817](https://github.com/boxd-sh/virtax/issues/2817) | 0.1.26 |
| `ethtool -L` in the machine never returns, and holds the kernel's network lock | Monitor, net | [#2820](https://github.com/boxd-sh/virtax/issues/2820) | 0.1.26 |
| At a short pool, one refused header makes the reserve drain | Storage server | [#2844](https://github.com/boxd-sh/virtax/issues/2844) | 0.1.26 |
| A folder that an image's layer removed comes back with its old files | Images | [#3023](https://github.com/boxd-sh/virtax/issues/3023), [#3221](https://github.com/boxd-sh/virtax/issues/3221) | 0.1.27, 0.1.30 |
| Python 3.13 refuses every certificate of the cluster's own CA | Certificates | [#3154](https://github.com/boxd-sh/virtax/issues/3154) | 0.1.29 |
| Two pools that are one NVMe namespace are taken, and the same bytes are handed out twice | Installer, pools | [#3133](https://github.com/boxd-sh/virtax/issues/3133) | 0.1.28, in part |

The first four were met by the proofs: a machine was lost, or a device fell silent. The other 59 came from reading the code. [All 63 with their state](REFERENCE.md#every-report) · [how each was found](docs/found.md) · [the tests and mends](upstream) · [on virtax's tracker](https://github.com/boxd-sh/virtax/issues?q=author%3ALSUDOKO)

## What was hard, and how it is solved

**1. A monitor can die between a device's work and the processor hearing of it.** Make the write again, and a packet or payment may go out twice. Leave it out, and it is lost. So every processor numbers its exits, and a device writes the number of the exit into a double-buffered journal page that one store puts in use. The next monitor compares the two: a write that the journal has is not made again, one that it does not have is made, and a read is given its old answer. [26 places between two such stores](REFERENCE.md#death-at-each-of-26-places) were each tried: nothing was made twice or lost.

**2. KVM answers only the memory that made the machine.** Descriptors handed to another process are no use: KVM checks the `mm`. So the keeper is made with `clone(CLONE_VM | CLONE_FILES)`. It is a process of its own that a SIGKILL of the monitor does not reach, in the same address space, asleep on the monitor's pidfd.

**3. When the keeper is killed too, no process is left that could ever join that memory again.** The kernel module holds the `mm` and the open files, and has a kernel thread make a new process inside them, in the way the kernel makes init. That is how a machine outlives `cgroup.kill` and the out-of-memory killer.

**4. Two owners would destroy it.** On one server a single compare-and-swap in shared memory says whose the machine is. Between two servers virtax's replicated log does, and refuses the second one. A server that was only cut off holds its machine still before the other may have it.

**5. A lost server takes with it what nobody else has seen.** Every 40 ms the other server gets processor state, changed pages and the disks' marks, and **nothing that the machine sends goes out until the other server has answered**. So no client has ever heard something that the next owner does not know.

**6. A server that comes back is dangerous.** It has its own unsynced copies of disk layers that the other one closed meanwhile. The proof found this as zeros in an SQLite file two losses later, and [the mend](docs/lost-server.md#faults-it-met) is tested under virtax's own power-loss simulator.

**7. A monitor that hangs looks alive.** A heartbeat proves only that one thread runs. The watchdog looks at each processor's exit and each journal write on its own, so a stuck device handler is found behind a healthy timer. 26 of 26 places to hang were recovered.

[The design in full](docs/design.md), and [the ways that were not taken](docs/decisions.md).

## When the whole server is lost

<p align="center">
  <img src="docs/media/live-lost-server.webp" alt="From the film: one of two servers goes dark, and the second one goes on with the machine" width="100%">
  <br><sub>From the project's film. The picture is an illustration, the numbers are measured.</sub>
</p>

This is in the release since v0.5.0. Both servers get the worker, a machine asks for it by label, and the guard keeps somebody standing by:

```sh
sudo ./ninelives standby virtax-worker       # on each server, under running machines
vx machine create ... --label standby=true
./ninelives guard                            # wherever vx runs: a new standby after each loss
```

The guard was tried on its own ¹: ten times three workers were lost in a row and nobody asked for the next one. **30 of 30 losses were survived**, each time over one TCP connection, half of them with a machine of 4 processors and 4 GiB. After a loss the machine had nobody standing by for 2.6 s in the median and 24.7 s at the worst. [Data](evidence/2027-01-02-guarded).

| What happens to the server, on AWS | Survived | The client waited, at most |
| --- | ---: | ---: |
| Linux reset at once | **5 of 5** | 4.0 s |
| Kernel panic | **3 of 3** | 4.0 s |
| Cut from the network | **3 of 3** | 4.0 s |
| Worker and storage server killed | **4 of 4** | 4.0 s |
| The server that stands by is reset | **2 of 2** | 2.1 s |

The AWS turns ran on the same six commits before they were released. The released worker itself is proven on one server only: [put under a running machine, and taken away again](prove/standby).

**It has a price, only for machines that ask for it:** an answer takes 41 ms instead of 1 ms, and a busy processor gets 45% of its work done. It is for a small service that must not go away. [Protocol, failures and costs](docs/lost-server.md).

## How it was built and tested

Each claim has a control on untouched virtax, a harness that anyone can run, and raw data.

| The same test on | Stock virtax 0.1.30 | Nine Lives |
| --- | --- | --- |
| A kill of the monitor | The machine is gone at the first one | 1,000 of 1,000 in a row |
| A monitor that hangs | The client times out | 100 of 100 recovered |
| A reset of the server | The connection is reset, and the machine starts cold | The same connection goes on |
| A lost worker under 16 open transactions ¹ | No progress in 15 s | All 16 commit on their connections |
| **While nothing fails**, over ten runs | | Disk, net and processor as fast as stock within the noise, 0.2 MiB more memory, ready 0.08 s later |

- **Deaths at the worst moment.** A build that dies at each of 26 named places between two stores, in four ways. Kills of the keeper at its work, of each new monitor within 3 ms, by `cgroup.kill` and by the out-of-memory killer.
- **A client that cannot be fooled.** One TCP connection, every answer numbered, a hash over all that the machine's memory ever had, and every disk block read back with the cache dropped.
- **Tests.** The patched monitor passes 332 of its tests in CI, and 187 more cover the tool, the harnesses and the archived evidence. The storage part runs in virtax's power-loss simulator.
- **Failures are kept.** [Every run that failed](REFERENCE.md#runs-that-failed-and-what-they-mended) is there with its data and what it mended, four lost machines of earlier builds among them.

## Try it

On an empty Ubuntu 26.04 server with KVM, one command installs virtax, puts Nine Lives in, kills the monitor three times and then monitor and keeper together, and checks a database that was writing all along:

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives && ./try
```

On a server that runs virtax 0.1.30 already, with the files of [the release](https://github.com/LSUDOKO/nine-lives/releases/latest):

```sh
sudo ./ninelives install virtax-vmm     # running machines go on
sudo ./ninelives renew                  # and get the new monitor, one after the other
sudo ./ninelives undo                   # virtax's own programs are back
```

Without a server, `./try --offline` checks the archived runs again on any computer with Python.

## Limits

- **One server lost and nobody standing by ends its machines**, as on any virtax. Both servers lost ends them too.
- On AWS standing by was tried with one processor and 256 MiB. Up to 4 processors and 4 GiB were tried on one runner only. Control node, ingress and object storage have to stay up. `vx machine exec` sessions and connections that go out under the server's own address are not carried over.
- The servers on AWS were reset, panicked, cut off or terminated through EC2. Nobody pulled a physical plug, and the PostgreSQL trials did not use separate servers at all.
- The kernel module needs the kernel's headers. Without it, monitor and keeper killed in the same instant end the machine.
- The watchdog is off by default. Nine monitors in a row that live less than 250 ms each end the machine. x86-64 only.
- Under heavy load a client waits longer than the machine stands still: [290 to 472 ms](docs/continuity.md#heavy-client-latency) at worst in one test.

[All limits](REFERENCE.md#limits) · [Prior work](REFERENCE.md#prior-work): Remus holds output back as the two-server part does. Orthus, QEMU and Cloud Hypervisor replace a monitor that is alive and helps. Here it may be dead. · [Licence](NOTICE.md)

Made from scratch for the [virtax holiday hackathon](https://virtax.dev/hackathon), December 2026 to January 2027.
