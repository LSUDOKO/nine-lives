<p align="center">
  <a href="https://nine-lives.adoranto737.workers.dev"><img src="docs/media/hero.jpg" alt="Nine Lives. Crash it, freeze it, replace it, lose its server: the machine goes on. 25,015 forced deaths survived. 16.7 ms median standstill. 501 of 501 machines back after all of virtax was killed. 17 of 17 server losses and kills survived on AWS." width="100%"></a>
</p>

<p align="center">
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/prove.yml"><img alt="Proofs on main" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/prove.yml?branch=main&style=for-the-badge&label=proofs&labelColor=130b09"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/try.yml"><img alt="./try on an empty server" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/try.yml?style=for-the-badge&label=./try&labelColor=130b09"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/LSUDOKO/nine-lives?style=for-the-badge&color=ff5a36&labelColor=130b09"></a>
</p>

<p align="center">
  <a href="https://youtu.be/1k90NsDtLxY">Film, 2:59</a> ·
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
| **8 servers are lost in a row** under two machines at once, one of them with PostgreSQL 17, and the last two for good | **8 of 8** on AWS, with the released files. 28,285 answers and 109,274 commits, none lost | [data](evidence/2027-01-03-release) |
| Its server is terminated for good, in the middle of a connection | The client waited 4.0 s and went on over the same connection | [data](evidence/2027-01-02-lost-server/terminated.json) |
| Three workers are lost one after the other under PostgreSQL, each a server of its own in all but kernel and disk pool ¹ | 10 trials: 480 of 480 open transactions committed on their first connections, 394,680 write receipts matched | [data](evidence/2027-01-02-encoding) |
| The same while one bit is flipped in one of 200 packets between them ¹ | 10 trials: 480 of 480 transactions again, and 274,196 of 274,196 rows | [data](evidence/2027-01-02-damaged-links) |

¹ Network namespaces on one GitHub runner, each with a worker, a storage server and monitors of its own. Each loss kills all of them and takes the network away.

## This happens in production

| What happens | Who reports it | What Nine Lives shows against it |
| --- | --- | --- |
| **A bug kills the monitor.** A guest could make Firecracker's VMM panic by resizing a queue, and crash the QEMU process on the host through a double free | [CVE-2026-5747](https://github.com/firecracker-microvm/firecracker/security/advisories/GHSA-776c-mpj7-jm3r), [CVE-2024-3446](https://www.cve.org/CVERecord?id=CVE-2024-3446) | 1,000 deaths by SIGSEGV, SIGBUS, SIGILL and SIGABRT: all survived, and the write that crashed one monitor does not crash the next |
| **The monitor hangs and is not dead.** A signal came while a thread held the logger's lock, and Firecracker's VMM and its API hung | [Firecracker 1.17.0, changelog](https://github.com/firecracker-microvm/firecracker/blob/main/CHANGELOG.md) | 100 of 100 hangs found and ended, a stuck device handler behind a healthy timer too |
| **The host's own software kills machines.** After a kernel release leaked memory, several customer VMs of Google's crashed for want of it | [Google, VEE 2018](https://dl.acm.org/doi/10.1145/3186411.3186415) | 4,040 deaths with the kernel module loaded, by `cgroup.kill` and the out-of-memory killer too: all survived |
| **The server goes.** On any given day fewer than 0.1% of Microsoft's cloud nodes fail, each with all its VMs, and that was still the main cause of its downtime | [Microsoft, ESEC/FSE 2018](https://hongyujohn.github.io/NodeFailures.pdf) | 17 of 17 losses and kills on AWS, over one TCP connection |
| **And then the memory is lost.** AWS's automatic recovery looks to the machine like an unplanned reboot, and what was in RAM is gone | [AWS, EC2 user guide](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-recover.html) | Same memory, same boot, same processes, same connections |
| **A monitor has to be replaced under customers.** To upgrade 45,000 VMs by live migration took Alibaba 15 days | [Orthus, ASPLOS 2019](https://doi.org/10.1145/3297858.3304034) | `ninelives renew`: a new build under five running machines in 37 to 184 ms each, on the same server |
| **A request cut off midway may have happened or not,** and to try again can do it twice | [AWS Builders' Library](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/), [Stripe](https://stripe.com/blog/idempotency) | 480 of 480 open PostgreSQL transactions committed once, on the connection they began on |

### What such failures cost

None of these companies ran Nine Lives, and the last column says what each cause was. The first and the third are this project's own case, as servers died under running machines. At OVHcloud that was a proven risk, and it was patched in time.

| Incident | What was lost | Cause |
| --- | --- | --- |
| [Onidel, Singapore, 5 October 2026](https://trust.onidel.com/reviews/2026-10-05-singapore-cluster-outage/) | **All 17 hypervisors** restarted within 40 seconds of each other, and around **1,800 VMs** were down for two to eight hours | A failing memory module in one server, and the cluster's own watchdogs |
| [OVHcloud, July 2026](https://blog.ovhcloud.com/en/posts/cve-2026-53359-kvm-patching-lessons-learned/) | Tens of thousands of servers with about **1,000,000 VMs** had to be patched. In its test an unpatched server crashed in about two minutes, which in production takes several hundred VMs with it | A bug in KVM, CVE-2026-53359 |
| [AWS, us-east-1, June 2012](https://aws.amazon.com/message/67457/) | About **7% of the region's EC2 instances** went down at once | Power |
| [DBS and Citibank, October 2023](https://www.mas.gov.sg/news/parliamentary-replies/2023/oral-reply-to-parliamentary-question-onbanking-services-disruption-of-dbs-and-citibank) | About **2.5 million payments and cash withdrawals** could not be completed, and up to 810,000 logins failed | Cooling of a data centre. The banks' move to their second sites did not fully work |
| [GitHub, October 2018](https://github.blog/news-insights/company-news/oct21-post-incident-analysis/) | 43 seconds without a network link became **24 hours and 11 minutes** of degraded service. One database cluster had **954 writes** that the other site never got | A failover to a copy that did not have the last writes |
| [Delta Air Lines, July 2024](https://www.sec.gov/Archives/edgar/data/27904/000168316824005369/delta_8k.htm) | **$380 million** of revenue and **$170 million** of extra cost, and about 7,000 flights cancelled | The CrowdStrike update that crashed Windows |
| [Uptime Institute's survey, 2025](https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.AnnualOutageAnalysis.pdf) | For **54%** the last significant outage cost more than **$100,000**, and for one in five more than **$1 million** | All causes, 91 answers |

GitHub's 954 writes show what a copy that is a little behind does: the world has seen something that the copy has not. [Problem 6](#what-was-hard-and-how-it-is-solved) is that one, and it is why no answer leaves the machine here before the other server has all that led to it.

**It is known to be hard.** In 2025 engineers of Alibaba Cloud wrote that they [know of no major public cloud](https://doi.org/10.1145/3676642.3736124) that has taken up primary and backup VMs, because of what they cost in speed and bandwidth. VMware's fault tolerance, in [its paper of 2010](https://pdos.csail.mit.edu/6.824/papers/vm-ft.pdf), was for machines with one processor. Remus, which the two-server part here follows, made a kernel build take [31 to 103% longer](https://www.usenix.org/legacy/event/nsdi08/tech/full_papers/cully/cully.pdf) at 10 to 40 checkpoints a second, on the hardware of 2008.

## What was hard, and how it is solved

At each of these the obvious way fails. Under the table each has its answer, its test and its code.

| | The problem | What the obvious way does | The answer | Proof |
| ---: | --- | --- | --- | --- |
| 1 | A device write is half done as the monitor dies | Made again, a payment goes out twice. Left out, it is lost | A journal that names the processor's exit: the write is made exactly once | Death at each of 26 places, 237 deaths, none twice, none lost |
| 2 | KVM refuses every process but the one that died | A helper that was handed the descriptors gets an error | A keeper in the same address space | [Shown against the kernel alone](prove/probes) |
| 3 | A dead thread may hold any lock | The keeper calls `malloc` or writes to the log, and hangs for ever. It did here, [at kill 63](evidence/2027-01-01-torn-timeout), and the same kind of lock [hung Firecracker](#this-happens-in-production) | A keeper that takes no lock at all | 1,000 rounds in a row with the keeper itself killed |
| 4 | The keeper is killed too | No process is left that may ever join that memory | The kernel makes a new process in the memory of the dead | 4,040 deaths, and 501 machines at once |
| 5 | Two owners would destroy the machine | A timeout decides, and a slow server is taken for a dead one | One compare-and-swap, or virtax's cluster log. Never a clock | A live server cut from the network: 3 of 3 |
| 6 | A client may know more than the next server | A copy some milliseconds old has never heard of the answer | Nothing goes out before the other server has it | 127,677 answers in order, none wrong |
| 7 | A lost server comes back with old disk data | It trusts its own copy, and the disk rots two losses later. [It did](evidence/2027-01-02-lost-server) | A synced record of who stood by | virtax's power-loss simulator, and every line read from the disk |
| 8 | A monitor that hangs looks alive | A heartbeat proves that one thread runs | Each exit and each journal write is watched | 100 of 100 hangs, and quiet under slow storage |
| 9 | The write that broke one monitor breaks the next | It is made again, and the next monitor crashes as well | It is left out for the one after | 1,000 crashes by four signals |
| 10 | Storage still writes for the dead | Wait, and the machine stands still. Do not, and an old write lands on a new one | The machine runs, and only its disk waits | 16.5 ms to run, 27,869 blocks right |

**1. A monitor can die between a device's work and the processor hearing of it.** Make the write again, and a packet or a payment may go out twice. Leave it out, and it is lost. So every processor numbers its exits, and a device writes the number of the exit into a double-buffered journal page, which one store puts in use. The next monitor compares the two:

| The processor stopped at | What is done | So |
| --- | --- | --- |
| A write that the journal has | Nothing | It is not made twice |
| A write that the journal does not have | It is taken from the page KVM shares, and made | It is not lost |
| A read | It is dropped, for KVM has not moved past it. If the register changes when it is read, the old answer is given | The guest sees one answer |

*Tested* by a build that dies at [each of 26 places between two such stores](#death-at-each-of-26-places), in four ways: 237 deaths, nothing made twice or lost. *Read* [the journal](docs/design.md#the-journal).

**2. KVM answers only the memory that made the machine.** The obvious way is to pass the descriptors to a helper. They are no use there: KVM checks the `mm` of the caller and refuses. So the keeper is made with `clone(CLONE_VM | CLONE_FILES)`. It is a process of its own that a SIGKILL of the monitor does not reach, in the same address space, asleep on the monitor's pidfd. It costs one stack. *Tested* against the kernel alone by [`prove/probes`](prove/probes). *Read* [the keeper](docs/design.md#the-keeper).

**3. A dead monitor's threads may have left any lock held.** The keeper lives in that memory, so one call of the C library or one line in the log can hang it for ever. So it takes no lock: it calls the kernel directly, has an allocator of its own, and never writes to the monitor's log. This was learned the hard way. In [one run](evidence/2027-01-01-torn-timeout) a keeper fell silent at kill 63, most likely at the log's lock. *Tested* since by 1,000 rounds in a row in which the keeper itself is killed at its work. *Read* [0012](patches/0012-Have-one-new-monitor-at-a-time.patch).

**4. When the keeper is killed too, no process is left that could ever join that memory again.** `clone` shares only the caller's own, and the caller is dead. So the kernel module holds the `mm` and the open files, and has a kernel thread make a new process inside them, in the way the kernel makes init. That is how a machine outlives `cgroup.kill` and the out-of-memory killer. *Tested* by 4,040 deaths in CI with the module loaded. The signed module also loads with Secure Boot on, and there a small KVM machine [outlived 20 of 20 kills](evidence/2027-01-02-secure-boot) of all its holders. *Read* [`ninelives.c`](kernel/ninelives.c), 357 lines.

**5. Two owners would destroy the machine.** On one server a single compare-and-swap in shared memory says whose it is, and a keeper that follows a killed one first takes the offer back from any monitor that was started already. Between two servers virtax's replicated log decides, and refuses the second one. A server that was only cut off holds its machine still after 2 s, before the other may ask for it at 3 s. *Tested* by kills at the work of each new owner, and by cutting a live server from the network. *Read* [0011](patches/0011-Have-a-machine-outlive-keeper-and-monitor-killed-at-.patch).

**6. A lost server takes with it what nobody else has seen.** A copy that is some milliseconds old is not enough: a client may have heard an answer that the copy does not know of. So the other server gets processor state, changed pages and the disks' marks in rounds, many times a second, and **nothing that the machine sends goes out until the other server has answered**. *Tested* by a client that numbers and hashes each answer, and by 16 PostgreSQL sessions with a transaction open at each loss. *Read* [0015](patches/0015-worker-another-worker-stands-by-with-a-machine-and-h.patch).

**7. A server that comes back is dangerous.** It has its own unsynced copies of disk layers that the other one closed meanwhile, and it trusts them. The proof found this as zeros in an SQLite file two losses later. Before the disk was read with the cache dropped, nothing showed it: the machine's memory hid it. Now each server keeps a synced record of who stood by. *Tested* under virtax's own power-loss simulator. *Read* [0016](patches/0016-storage-a-lost-server-s-own-copy-of-a-layer-is-not-r.patch) and [0017](patches/0017-storage-a-worker-that-comes-back-completes-no-layer-.patch).

**8. A monitor that hangs looks alive.** A heartbeat proves only that one thread runs. The watchdog looks at each processor's exit and each journal write on its own, so a stuck device handler is found behind a healthy timer. A slow disk or a paused machine must not set it off. *Tested* by 100 freezes, by a hang at each of 26 places, and by slow storage, pause, capture and hibernation, in which it stayed quiet. *Read* [0013](patches/0013-watchdog.patch) and [WATCHDOG.md](WATCHDOG.md).

**9. The write that broke one monitor breaks the next.** A crash is worse than a kill. The kernel reports the death only after the core dump, a panic ends one thread and leaves a monitor that only looks alive, and making the lost write again crashes the new monitor too. So there is no dump, a panic in a thread that serves the machine ends the monitor, and a write at which a new monitor crashed is left out for the one after it. *Tested* in two parts: 1,000 deaths by SIGSEGV, SIGBUS, SIGILL and SIGABRT for the crash, and in `prove/points` a write that does crash its monitor, of which [no more than that write is lost](evidence/2027-01-01-thousand-0.1.30/console/points.txt). *Read* [0006](patches/0006-End-a-monitor-that-crashes-at-once-and-say-where-it-.patch) and [0007](patches/0007-Do-not-give-a-device-the-write-that-crashes-its-moni.patch).

<p align="center">
  <img src="docs/media/film-crash.gif" alt="From the film: a monitor breaks into pieces, its keeper lights the next one, the write that broke it is left out, and the machine runs before its disk is joined again" width="720">
  <br><sub><b>Problems 9 and 10, from the project's film.</b></sub>
</p>

*In words:* the monitor is the big lamp, and it breaks into pieces. The small lamp beside it, the keeper, still glows and lights the next monitor. The write that broke the first one is left out. The machine runs at once, and its disk is joined after that. Above it stands the proof: death at 26 places, 237 deaths, nothing made twice.

**10. The storage server may still be writing for the dead monitor.** To wait for it holds the machine still. Not to wait may put an old write over a new one. So the machine runs at once, and only its disk waits: new requests stay in the queue, which is in the machine's own memory, until the old session is over. *Tested* by killing monitor and storage server together 60 times: the machine ran after 16.5 ms in the median, its disk after 592.0 ms, and 27,869 blocks read back right. *Read* [0008](patches/0008-Let-a-machine-run-before-its-disks-are-joined.patch).

[The design in full](docs/design.md), and [the ways that were not taken](docs/decisions.md).

## See it

<p align="center">
  <img src="docs/media/all.gif" alt="A real terminal: one line ends every process of virtax on the server, and the client's connection goes on" width="100%">
  <br><sub><b>A real terminal, in real time.</b> One line kills the worker, the storage server, the control node, the ingress, two monitors and two keepers. The machine stood still for 28.8 ms and its connection went on.</sub>
</p>

*In words:* the client has 6,052 answers in order when the last of virtax's control groups is killed. Its slowest answer in those two seconds takes 99.5 ms, and it goes on to 6,885 over the same connection. `ninelives history` says: life 6, ended by a death, stood still for 28.8 ms, now in life 7. `uptime` in the machine still says 2 minutes: it never booted again.

<p align="center">
  <a href="https://youtu.be/1k90NsDtLxY"><img src="docs/media/film.jpg" alt="The film of Nine Lives on YouTube. A module with a dead, smoking lamp stands beside a smaller one that still glows. Killed. Still running. Same machine, same connection." width="100%"></a>
  <br><sub><b><a href="https://youtu.be/1k90NsDtLxY">The film, 2 min 59 s.</a></b> Its maker tells what it is for, and the kill in it is a real recording: 22.2 ms, over one connection. It gives 41 ms for an answer while a second server stands by, which was so by the clock. It is 8.5 ms now, or 19 to 20 ms where one question follows the other.</sub>
</p>

| If you have | |
| --- | --- |
| one minute | [Watch a kill step by step](https://nine-lives.adoranto737.workers.dev), or [replay all 9,100](https://nine-lives.adoranto737.workers.dev/runs) |
| five minutes | [Ten hard problems](#what-was-hard-and-how-it-is-solved), each with its answer and its test |
| no server | `./try --offline` checks the archived runs again with Python |
| ten minutes and KVM | [`./try`](#try-it) kills monitor and keeper under a database |
| three servers | [Take one of them away](experiments/lost_server) |

**Contents:** [it happens in production](#this-happens-in-production) · [what was hard](#what-was-hard-and-how-it-is-solved) · [what it does with virtax](#what-it-does-with-virtax) · [the architecture](#the-architecture) · [one kill, step by step](#how-it-works-one-kill-step-by-step) · [results in full](#results-in-full) · [when the server is lost](#when-the-whole-server-is-lost) · [when two are lost](#when-two-servers-are-lost) · [what it costs](#what-it-costs) · [how it was tested](#how-it-was-built-and-tested) · [try it](#try-it) · [use it](#use-it) · [what it needs](#what-it-needs) · [prior work](#prior-work) · [the repository](#the-repository)

## What it does with virtax

It is not a tool beside virtax. It is twenty-two patches inside virtax 0.1.30, and a new owner always comes in by virtax's own road: its `prepare`, its `restore`, its live move, its cluster log.

| Part of virtax | What changed in it | Read |
| --- | --- | --- |
| **Monitor** `virtax-vmm` | A keeper process, a journal of what each device was told, a hand-over that ends in virtax's own `prepare` and `restore`, a watchdog | [0004](patches/0004-A-machine-outlives-its-monitor.patch), [0013](patches/0013-watchdog.patch) |
| **Worker** `virtax-worker` | A live move that never ends: another worker holds the machine as it was at its last round, and takes it when this one is lost | [0015](patches/0015-worker-another-worker-stands-by-with-a-machine-and-h.patch) |
| **Storage server** | A mark in each layered disk's log for every round, and a record of who stood by, so that a server that comes back does not trust its stale copy | [0014](patches/0014-storage-a-mark-that-a-worker-standing-by-takes-a-los.patch), [0016](patches/0016-storage-a-lost-server-s-own-copy-of-a-layer-is-not-r.patch) |
| **Cluster log** | No code, one test: virtax's own log decides which worker has the machine. No clock does | [protocol](docs/lost-server.md#how-it-works) |
| **Kernel** | A module beside virtax's own. It holds memory and descriptors when every process that had them is dead | [`ninelives.c`](kernel/ninelives.c) |
| **Operator** | `install`, `renew` a build under running machines, `standby`, `guard`, `undo` | [`ninelives`](ninelives) |

**What of virtax it stands on.** None of these was written anew, and each is used at every take-over:

| virtax has | Nine Lives uses it for |
| --- | --- |
| Guest memory with a name in the kernel | The next monitor maps the same memory. Nothing is copied |
| The versioned format in which a machine moves | The keeper writes the dead monitor's machine in it, so the next one reads what it would read after a live move |
| `prepare` and `restore` | The only way in: for the next monitor, for a new build, and on the other server |
| A storage server that is a process of its own | The disks outlive their monitor, and requests in flight are found in shared memory |
| `vx machine move` | To stand by is a live move that does not switch |
| The replicated cluster log | It says which server has the machine, and refuses the second one |
| The layers of a disk | The server that takes over writes a new layer, and the lost one's stays as it was at the mark |
| The installer, its services and its module key | `ninelives install` and `undo` put one file in place and back, and the kernel module is signed as virtax's own |

<details>
<summary><b>All 22 patches, one by one: 7,213 lines added and 281 taken away, tests among them</b></summary>
<br>

| Patch | Part of virtax | What it does | Files | Lines |
| --- | --- | --- | ---: | ---: |
| [0001](patches/0001-Serve-on-a-listener-that-listens-already.patch) | init | A program in the machine may serve on a listener that is open already | 2 | +25 −1 |
| [0002](patches/0002-Say-a-machine-s-fittings-as-they-are-ordered.patch) | Monitor | A machine's fittings are told as they are ordered | 1 | +56 −0 |
| [0003](patches/0003-Read-a-processor-s-state-without-a-word-of-it.patch) | Monitor | A processor's state is read without one line in the log | 3 | +29 −8 |
| [0004](patches/0004-A-machine-outlives-its-monitor.patch) | Monitor | **The keeper, the journal, and the hand-over** to the next monitor | 28 | +2,964 −77 |
| [0005](patches/0005-Give-each-processor-one-place-in-a-page-of-the-journ.patch) | Monitor | Each processor has one place of its own in a page of the journal | 1 | +60 −14 |
| [0006](patches/0006-End-a-monitor-that-crashes-at-once-and-say-where-it-.patch) | Monitor | A monitor that crashes ends at once, and says where it was | 5 | +281 −2 |
| [0007](patches/0007-Do-not-give-a-device-the-write-that-crashes-its-moni.patch) | Monitor | A device is not given again the write that crashed its monitor | 4 | +102 −8 |
| [0008](patches/0008-Let-a-machine-run-before-its-disks-are-joined.patch) | Monitor | A machine runs before its disks are joined | 9 | +345 −32 |
| [0009](patches/0009-Have-a-monitor-die-at-a-place-that-a-proof-names.patch) | Monitor | A build that dies at a place which a proof names | 12 | +285 −1 |
| [0010](patches/0010-Raise-a-vector-that-was-masked-as-its-monitor-died.patch) | Monitor | An interrupt that was masked as its monitor died is raised again | 2 | +30 −2 |
| [0011](patches/0011-Have-a-machine-outlive-keeper-and-monitor-killed-at-.patch) | Monitor | **A machine outlives keeper and monitor** killed at once | 5 | +501 −13 |
| [0012](patches/0012-Have-one-new-monitor-at-a-time.patch) | Monitor | There is one new monitor at a time | 2 | +147 −11 |
| [0013](patches/0013-watchdog.patch) | Monitor | **The watchdog**, for a monitor or a device that hangs | 8 | +193 −1 |
| [0014](patches/0014-storage-a-mark-that-a-worker-standing-by-takes-a-los.patch) | Storage | A mark in a disk's log, at which another server takes the disk over | 5 | +172 −4 |
| [0015](patches/0015-worker-another-worker-stands-by-with-a-machine-and-h.patch) | Worker, storage, monitor | **Another worker stands by**, and has the machine when its own is lost | 41 | +1,338 −55 |
| [0016](patches/0016-storage-a-lost-server-s-own-copy-of-a-layer-is-not-r.patch) | Worker, storage | A lost server's own copy of a layer is not read once the other has closed it | 15 | +236 −10 |
| [0017](patches/0017-storage-a-worker-that-comes-back-completes-no-layer-.patch) | Worker, storage | A worker that comes back completes no layer that the other has closed | 5 | +138 −4 |
| [0018](patches/0018-vmm-a-resume-that-ends-the-hold-of-what-the-nets-sen.patch) | Monitor | A machine that may speak again starts its nets again | 4 | +23 −3 |
| [0019](patches/0019-vmm-the-keeper-s-handlers-run-on-the-alternate-stack.patch) | Worker, monitor | The keeper's signal handlers run on a stack of their own | 2 | +19 −2 |
| [0020](patches/0020-worker-its-help-says-which-release-of-virtax-it-is-f.patch) | Worker | Its help says which virtax it is for | 1 | +7 −0 |
| [0021](patches/0021-storage-what-a-lost-worker-wrote-late-is-no-part-of-.patch) | Storage | What a lost worker wrote late is no part of a layer that the other closed | 3 | +105 −18 |
| [0022](patches/0022-worker-a-machine-that-has-nothing-to-send-is-held-le.patch) | Worker, monitor | A silent machine is held less often, and one that speaks is held at once | 6 | +157 −15 |

They apply in this order to virtax 0.1.30, and [the fork](https://github.com/LSUDOKO/virtax) has them as commits.
</details>

The monitor was also killed while virtax paused, resized, hibernated or restarted the machine: [15 of 15 such moments](REFERENCE.md#fifteen-shapes-of-a-machine) came out right.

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

## The architecture

<p align="center">
  <img src="docs/media/architecture.png" alt="Diagram. The monitor, the journal and the keeper share one address space. The keeper sleeps on the monitor's pidfd. After a death it reads the journal and KVM, and starts a new monitor, which maps the guest memory by name, is handed the taps and joins the storage server again. The kernel module makes a keeper when both are dead." width="100%">
</p>

*In words,* each box of the picture and what it does:

| Box | What it is | While the machine runs | After a death |
| --- | --- | --- | --- |
| **Monitor** | `virtax-vmm`, one process for each machine | Runs the processors through KVM and is the machine's devices | It is gone |
| **Journal** | Shared memory, two pages for each part of a device | Gets a note of each device write before the machine goes on. One store puts the new page in use, so no death leaves half a note | Says what the devices had been told, and by which exit of which processor |
| **Keeper** | A process made by `clone` with `CLONE_VM` and `CLONE_FILES`: the monitor's memory and descriptors, its own life | Sleeps on the monitor's pidfd, and takes no processor time | Reads registers, clock and interrupt controllers from KVM, joins them with the journal, and starts a new monitor |
| **New monitor** | `virtax-vmm` again, the same build or another | Is not there | Maps the memory by name, is handed the taps, joins the storage server, and makes the machine its own with one compare-and-swap |
| **KVM, guest memory, tap** | In the host's kernel | Hold registers, memory and packets | Stay as they are, for the keeper has them open |
| **Storage server** | virtax's own process | Serves the disks | Stays, and the next monitor joins it again |
| **Nine Lives' kernel module** | 357 lines beside virtax's module | Holds the memory and the descriptors | If monitor and keeper died together, it makes a new keeper in the memory of the dead |
| **Server B** (not in this picture) | A second virtax worker | Has the machine as of its last round | Takes it when the whole server is lost: [the picture of that](#the-protocol) |

## How it works: one kill, step by step

<p align="center">
  <img src="docs/media/how-steps.jpg" alt="Four pictures of one server. 1: a machine at work with its monitor lit. 2: the monitor dies, and a device write may be half done. 3: the keeper holds the machine, as it shares memory and descriptors. 4: a new monitor takes it, by virtax's own prepare and restore." width="100%">
</p>

*In words:* the machine works, and its monitor's lamp is lit. The monitor dies, and a device write may be half done. The keeper holds the machine, for it shares memory and descriptors with the dead. A new monitor takes the machine, by virtax's own `prepare` and `restore`.

<table>
<tr>
<td width="50%"><img src="docs/media/film-keeper.gif" alt="From the film: the keeper, a small lamp, next to the monitor, a large one, with clone(CLONE_VM | CLONE_FILES) above"><br><sub><b>The keeper.</b> A second process in the same memory: <code>clone(CLONE_VM | CLONE_FILES)</code>. A thin wire, the pidfd, tells it when the monitor is dead.</sub></td>
<td width="50%"><img src="docs/media/film-kill.gif" alt="From the film: the monitor goes out and another comes on, slowed 195 times, standing still for 17.7 ms while its client waited 37.3 ms"><br><sub><b>One kill, slowed 195 times.</b> A kill of an earlier recording: the machine stood still for 17.7 ms, and its client waited 37.3 ms.</sub></td>
</tr>
</table>

When a monitor dies, most of its machine is still there. What is missing is somebody who has the descriptors, and what the devices were told.

| Part of the machine | Who holds it | After the monitor's death |
| --- | --- | --- |
| Memory | virtax's kernel module, by name | Stays |
| Registers, interrupt controllers, clock | KVM, while somebody has the descriptors | The keeper has them |
| Packets on their way | The queues of the tap | The keeper has the descriptors |
| Disks | virtax's storage server | Stays, and requests in flight are marked in shared memory |
| What the devices were told: ring addresses, features, interrupt vectors | The monitor's own memory | The journal has it |

A kill then takes 14.4 ms, from the signal to the machine's next instruction:

| From, ms | To, ms | Takes, ms | What happens |
| ---: | ---: | ---: | --- |
| 0.0 | 4.3 | 4.3 | The keeper wakes, brings each processor to the boundary of an instruction, reads it from KVM, and joins it with the journal |
| 4.3 | 4.8 | 0.6 | It closes the disks' sessions and takes the taps from `vhost` |
| 4.8 | 8.0 | 3.1 | It starts a new monitor, with the taps, the socket and the state in a file in memory |
| 8.0 | 10.4 | 2.4 | virtax's own `prepare`: memory mapped by name, a new KVM machine |
| 10.4 | 14.4 | 4.0 | virtax's own `restore`, one compare-and-swap that says whose the machine is, and the processors run |

<p align="center">
  <img src="docs/media/chart-stages.png" alt="Where 14.4 ms go: read the machine 4.3, free its devices 0.6, start a process 3.1, prepare 2.4, restore 4.0" width="100%">
</p>

<sub>The mean of the 100 middle ones of 1,000 kills, measured on v0.3.0 and rounded. <a href="evidence/2026-12-28-moved/stages.json">Data</a>.</sub>

<p align="center">
  <img src="docs/media/takeover.png" alt="Sequence of a takeover: SIGKILL at 0 ms, read the machine from 0.0 ms, stop what served it from 4.3 ms, start the new process from 4.8 ms, prepare from 8.0 ms, restore from 10.4 ms, the processors run at 14.4 ms" width="100%">
</p>

*In words:* both pictures show the table above. The first has a bar for each step: 4.3, 0.6, 3.1, 2.4 and 4.0 ms. The second shows who speaks to whom. The monitor notes each device write in the journal until it is killed at 0 ms. The keeper reads KVM and the journal until 4.3 ms, starts the new monitor at 4.8 ms, and hands it descriptors and state. That one is a process at 8.0 ms, has a new KVM machine at 10.4 ms, says "it is mine" with the compare-and-swap, and the machine runs at 14.4 ms.

If the new monitor fails before the compare-and-swap, the keeper tries another, for up to 40 seconds. After it, the new monitor has a keeper of its own, and the next death goes the same way. `ninelives renew` uses this road too, so an update is proven by every kill.

## Results in full

Every row is one machine that lived through all of its deaths, while another asked it questions over one TCP connection. **Standstill** is from the kill until the next monitor has the machine. **The client's wait** is for the one answer that the kill held up. Times without a unit are in milliseconds.

### 9,100 deaths in public CI

[One run](https://github.com/LSUDOKO/nine-lives/actions/runs/53139622918) of 1 January 2027 on GitHub's runners, where KVM is nested and the server is shared. The monitor is that of v0.4.0. [All of the data](evidence/2027-01-01-thousand-0.1.30).

The code of v0.5.0 went through the same on 2 January, and [9,100 of 9,100 were survived again](evidence/2027-01-02-thousand-0.5.0), with 1,627,000 answers in order. After a plain kill the machine stood still for 15.8 ms in the median.

| What was killed | Survived | Standstill, half within | 99 of 100 | Longest | Client's wait, half within | 99 of 100 | Longest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| The monitor | **1,000 of 1,000** | **16.7** | 26.8 | 40.1 | 37.4 | 77.0 | 86.6 |
| One of four at random ² | **1,000 of 1,000** | **18.7** | 56.0 | 69.3 | 58.5 | 128.0 | 146.9 |
| Each new monitor within 3 ms of having the machine | **1,000 of 1,000** | **16.2** | 90.3 | 145.0 | 53.8 | 132.6 | 230.6 |
| The monitor, by SIGSEGV, SIGBUS, SIGILL or SIGABRT | **1,000 of 1,000** | **17.0** | 45.0 | 157.1 | 31.1 | 97.9 | 172.5 |
| The monitor of a machine with 4 processors and 4 GiB, 1.5 GiB filled | **1,000 of 1,000** | **14.7** | 37.2 | 112.1 | 25.7 | 61.7 | 120.7 |
| Monitor and storage server together | **60 of 60** | **16.5** | 23.2 | 23.2 | 37.6 | 58.0 | 58.0 |
| Monitor and keeper, one right after the other ³ | **1,000 of 1,000** | **18.9** | 47.8 | 95.5 | 32.8 | 104.9 | 135.7 |
| Both by the kernel in one step, `cgroup.kill` ³ | **1,000 of 1,000** | **13.3** | 47.7 | 151.5 | 28.8 | 73.5 | 161.6 |
| Both by the out-of-memory killer ³ | **40 of 40** | **25.5** | 64.9 | 64.9 | 50.6 | 118.2 | 118.2 |
| The monitor, then the keeper at its work ³ | **1,000 of 1,000** | **25.5** | 96.6 | 233.5 | 50.4 | 130.9 | 250.6 |
| One of four at random ² ³ | **1,000 of 1,000** | **15.3** | 70.3 | 145.4 | 45.0 | 105.5 | 177.0 |
| *Control: virtax's own monitor* | 0 of 1 | | | | | | |
| *Control: monitor and keeper, without the module* | 0 of 1 | | | | | | |

² The monitor, the keeper, the new monitor at its work, or the new monitor just after. ³ With the kernel module loaded.

<p align="center">
  <img src="docs/media/chart-kills.png" alt="Five scatter charts of 1,000 deaths each, with the standstill of each. The medians are 16.7 ms, 18.7 ms, 16.2 ms, 17.0 ms and 13.3 ms. The longest are 40.1, 69.3, 145.0, 157.1 and 151.5 ms." width="100%">
</p>

*In words:* a dot for each of 5,000 deaths, 1,000 in each of five charts, and no machine that did not go on.

| Chart | Half within | Longest |
| --- | ---: | ---: |
| The monitor killed | 16.7 ms | 40.1 ms |
| One of four at random | 18.7 ms | 69.3 ms |
| The new monitor killed within 3 ms of taking over | 16.2 ms | 145.0 ms |
| The monitor ended by SIGSEGV, SIGBUS, SIGILL or SIGABRT | 17.0 ms | 157.1 ms |
| Monitor and keeper killed together by the kernel | 13.3 ms | 151.5 ms |

The dots lie in one band from the first kill to the last: nothing grows slower with each death.

What the machines of the first four rows did meanwhile, and what they lost:

| | Monitor | Random | New monitor | Crash | Together |
| --- | ---: | ---: | ---: | ---: | ---: |
| Answers over one TCP connection, in order | 139,680 | 238,062 | 249,514 | 144,742 | **771,998** |
| Disk blocks written, read back and compared | 139,026 | 283,991 | 265,492 | 165,122 | **853,631** |
| Steps counted in memory | 18,158,000 | 31,851,000 | 32,383,500 | 19,425,500 | **101,818,000** |
| Answers lost, repeated or out of order | 0 | 0 | 0 | 0 | **0** |
| Blocks that differed | 0 | 0 | 0 | 0 | **0** |
| Boots | 1 | 1 | 1 | 1 | |

### 15,915 deaths on bare metal

An AWS `m5zn.metal` with 48 processors, 188 GiB and no hypervisor under it, with the same v0.4.0 monitor. First a full server, killed all at once:

| What is killed at once | Rounds | Machines that went on | Half of them within | The last one after |
| --- | ---: | ---: | ---: | ---: |
| The monitor of each of 200 machines | 10 | **2,000 of 2,000** | 135.7 | 234.1 |
| Every process of virtax, 201 machines on it ³ | 5 | **1,005 of 1,005** | 223.9 | 344.9 |
| The monitor of each of 500 machines | 5 | **2,500 of 2,500** | 438.5 | 742.1 |
| Every process of virtax, 501 machines on it ³ | 3 | **1,503 of 1,503** | 696.9 | 1,175.7 |

<p align="center">
  <img src="docs/media/chart-real.png" alt="A dot for each of 200 machines in each of ten rounds, and of 201 machines in each of five: when it ran again after the first kill. All of them by 234 ms, and by 345 ms when all of virtax was killed." width="100%">
</p>

*In words:* when the last of the machines ran again, counted from the first kill of its round. With the monitor of each of 200 machines killed, ten rounds: 234, 188, 199, 213, 206, 205, 199, 202, 191, 204 ms. With every process of virtax killed under 201 machines, five rounds: 345, 288, 290, 315, 293 ms.

The times are from the first kill of a round, so they include the killing of all the others. One more machine asked all of them over a TCP connection each, open from the first round to the last. virtax itself was back after 10 to 16 s, and the machines did not wait for it.

Then one machine, again and again:

| What is killed | Survived | Standstill, half within | 99 of 100 | Longest | Client's wait, half within |
| --- | ---: | ---: | ---: | ---: | ---: |
| The monitor | **1,000 of 1,000** | 20.3 | 36.5 | 67.0 | 22.5 |
| The monitor, by a crash | **500 of 500** | 16.6 | 47.7 | 113.7 | 18.5 |
| Each new monitor within 3 ms of having the machine | **500 of 500** | 26.3 | 55.7 | 66.7 | 35.4 |
| One of four at random ² | **500 of 500** | 24.1 | 90.4 | 105.1 | 27.8 |
| Monitor and storage server together | **60 of 60** | 23.8 | 35.3 | 35.3 | 25.3 |
| Monitor and keeper, one right after the other ³ | **500 of 500** | 34.6 | 56.8 | 71.5 | 36.8 |
| The monitor, then the keeper at its work ³ | **1,000 of 1,000** | 34.1 | 110.7 | 127.6 | 37.0 |
| Monitor and keeper in one step, by the kernel ³ | **1,000 of 1,000** | 22.4 | 51.9 | 71.1 | 24.4 |
| Both by the out-of-memory killer ³ | **40 of 40** | 23.2 | 49.5 | 49.5 | 25.1 |
| The monitor of a machine with 16 processors and 62 GiB, 16 GiB filled | **100 of 100** | 29.7 | 56.4 | 56.4 | 32.2 |

Together these ten answered 1,125,731 questions, and 669,617 disk blocks were written, read back and compared.

Two thirds of the standstill here are Linux itself: its network threads wait in `synchronize_rcu()` before the kernel gives out that the process is dead. With one setting of the kernel, `rcu_expedited`, a single machine stands still for **8.5 ms instead of 24**. Nine Lives does not set it, for it holds for the whole server. [Where the time goes, and the 3,400 deaths measured for it](docs/real-server.md#where-the-time-goes-and-how-to-have-less-of-it).

### Every process of virtax at once

| Where | Machines | Rounds | They ran again after |
| --- | ---: | ---: | ---: |
| GitHub, [`prove/everything`](prove/everything) | 2 | 10 of 10 | 16.9 to 37.1 ms |
| GitHub, 4 processors, [`prove/many`](prove/many) | 21 | 5 of 5 | 30 to 200 ms |
| Bare metal, `prove/everything` | 2 | 10 of 10 | 35.0 to 52.5 ms |

With 201 and 501 machines on bare metal: the table above. In the first row virtax was back after 5 to 45 s. Meanwhile one machine had asked the other 96,489 questions over one connection, the slowest answer took 50.0 ms, and each of 18,363 disk blocks read back right.

### Death at each of 26 places

A kill from outside hits whatever instruction the monitor happens to be at, and might never hit the few that lie between two stores. So a build for this proof alone can be told to die at each of 26 named places where something is half done. It dies there by SIGKILL, by a bad address, by `abort` and by a panic, while four processors write to and read from a device that counts how often. Each processor knows what the count must be.

| | |
| --- | ---: |
| Deaths, 2 to 28 at each of the 26 places | **237, all survived** |
| Counted writes, and as many reads | 2,620,492 |
| Writes made twice, or lost | **0** |
| Writes left out on purpose, as they crash their monitor | 1 |

It found one fault that thousands of random kills had not: a panic in the instant after the machine changed hands. [Output](evidence/2027-01-01-thousand-0.1.30/console/points.txt) · [JSON](evidence/2027-01-01-thousand-0.1.30/points.json)

<details>
<summary><b>What the proof printed, place by place</b></summary>
<br>
<p align="center">
  <img src="docs/media/proof-points.png" alt="Console output of prove/points: how many deaths there were at each of the 26 places, 237 in all, and six checks that say ok, among them that every write and read of every processor was made once" width="100%">
</p>

*The same in text:*

| Place | Deaths | Times passed | Place | Deaths | Times passed |
| --- | ---: | ---: | --- | ---: | ---: |
| `exit.begun` | 8 | 4,240,863 | `heir.set` | 8 | 215 |
| `exit.answer` | 8 | 1,413,467 | `heir.journaled` | 8 | 207 |
| `exit.done` | 22 | 4,240,508 | `heir.makes-a-write` | 3 | 162 |
| `exit.marked` | 8 | 4,240,481 | `heir.made-a-write` | 2 | 159 |
| `exit.over` | 8 | 4,240,471 | `heir.kept` | 8 | 194 |
| `part.written` | 8 | 17,186,726 | `heir.published` | 8 | 186 |
| `part.in-use` | 8 | 17,186,715 | `heir.remembered` | 8 | 178 |
| `count.journaled` | 28 | 1,413,265 | `heir.has-it` | 8 | 170 |
| `ticket.journaled` | 14 | 1,413,288 | `heir.said` | 8 | 192 |
| `heir.started` | 8 | 251 | `heir.running` | 8 | 162 |
| `heir.inherited` | 8 | 243 | `heir.done` | 8 | 149 |
| `heir.built` | 8 | 235 | `disk.joined` | 8 | 193 |
| `heir.joined` | 8 | 227 | `disk.started` | 8 | 167 |

`exit.*` is a processor's exit, `part.*`, `count.*` and `ticket.*` are the journal, `heir.*` is the new monitor at its work, and `disk.*` is a disk that is joined again.
</details>

### A monitor that hangs

The watchdog of v0.5.0, which is off unless a server asks for it. [Data](evidence/2027-01-02-watchdog).

| What was done | What came of it |
| --- | --- |
| The monitor frozen with SIGSTOP, 100 times in a row, during disk writes | **100 of 100** ended and replaced |
| Until such a freeze was noticed | 1.48 s in the median, 1.59 s at the longest |
| Standstill after that | 18.1 ms in the median, 29.9 ms at the longest |
| The client's wait, with all of it | 1.52 s in the median, 3.17 s at the longest |
| A hang at each of the 26 places, and a single stuck thread behind a healthy timer | **26 of 26** places recovered, and both stuck threads. At 13 of the places, all in a new monitor that is taking over or joining the disks, it took about 15 s. One more attempt did not fire and is not counted |
| Slow storage, a paused machine, a capture, hibernation and waking | No false alarm in this run |
| *Control: a freeze with the watchdog off* | *The client times out* |

### A new build, a broken build, and back

PostgreSQL 17 in one machine, a synchronous standby in another, the clients in a third. Each of three sessions opened a transaction and waited with it open until this was done to the monitor under the database, and only then committed:

| What was done to the monitor | The machine stood still |
| --- | ---: |
| Upgraded, v0.3.0 to v0.4.0 | 13.5 ms |
| Killed together with its keeper | 9.3 ms |
| Given a build that kills itself, so the build before went on | 16.2 ms |
| Rolled back to v0.3.0 | 10.2 ms |
| Upgraded again | 16.5 ms |

The sessions were the same from the first to the last, and all 15 transactions committed. It is one run with little load: it shows that sessions outlive these changes, not how fast a busy database is through them. [Data](evidence/2027-01-01-bank/concurrent.json).

<p align="center">
  <img src="docs/media/renew.gif" alt="Terminal recording: ninelives install, then ninelives renew. Five machines go on under the new build after 75.9, 184.2, 164.9, 77.4 and 37.4 ms, while a client keeps getting answers." width="100%">
  <br><sub>Five running machines get a new build, after 37.4 to 184.2 ms. The client's connection to the first of them holds.</sub>
</p>

*In words:* five machines get the new build after 75.9, 184.2, 164.9, 77.4 and 37.4 ms. The client goes from 3,252 to 6,979 answers in order over one connection. `ninelives status` then says `installed` for these five, and `before` for the sixth, which was left as it was.

## When the whole server is lost

<p align="center">
  <img src="docs/media/live-lost-server.webp" alt="From the film: one of two servers goes dark, and the second one goes on with the machine" width="100%">
  <br><sub>From the project's film. The picture is an illustration, the numbers are measured.</sub>
</p>

Since v0.5.0 a machine can ask for a second server that stands by. Both servers get the worker, the machine asks by label, and the guard keeps somebody standing by:

```sh
sudo ./ninelives standby virtax-worker       # on each server, under running machines
vx machine create ... --label standby=true
./ninelives guard                            # wherever vx runs: a new standby after each loss
```

It has a price, and only machines that ask for it pay. On AWS a question now and then is answered after 8.5 ms, not 0.9 ms, and questions without a pause each after 19 to 20 ms, not 0.4 ms. A machine that computes gets 93 to 95% of its work done while nobody asks, and 60% while it is asked without a pause ([all of it](#what-it-costs)). It is for a service that must not go away.

### The protocol

It is a live move that never ends. The machine runs on server A, and B stands by.

<p align="center">
  <img src="docs/media/lost.png" alt="Sequence. Many times a second: the client asks server A, A sends state, pages and disk marks to server B, the answer waits, B says it has it, and only now the answer goes to the client. Then server A is lost. B hears nothing for 3 s, asks the cluster log, is given the machine, runs it, and the client's TCP sends again and gets its next answer after 4.0 s at most." width="100%">
</p>

*In words,* and whose part each step is:

| Step | What happens | Whose it is |
| ---: | --- | --- |
| 1 | The machine is moved with `vx machine move`. Where the move would switch, it goes on instead | virtax's move |
| 2 | As soon as the machine has something to send, and every 240 ms while it has not, A holds the machine still, and takes its state and the pages it wrote. Each disk's log gets a **mark**: up to here the disk belongs to this round | new |
| 3 | B lays the memory, follows the disks exactly to the marks, and answers | new |
| 4 | What the machine sent during the round is **held back until B has answered** | new |
| 5 | If B hears nothing for 3 s, it asks the cluster log for the machine. If A is not answered for 2 s, it holds the machine still and asks the same log to call the move off. The log puts one first and refuses the other | virtax's log |
| 6 | B runs the machine from the last mark with `prepare` and `restore`. TCP sends again what was lost in between, and the connections go on | virtax's restore |

### When two servers are lost

**One after the other, the machine goes on, on real servers too.** On AWS 8 servers were lost in a row under two machines at once, 2 reset, 2 panicked, 2 cut from the network and 2 powered off for good, and [both machines went on with their first connections](#the-release-on-aws-8-servers-lost-in-a-row-two-machines-at-once). After each loss `ninelives guard` has the next server stand by, after 2.6 s in the median of its ten trials. In CI, three losses in a row were survived in [30 of 30 trials](#three-losses-in-a-row), each next loss once another server stood by. These servers were workers in network namespaces of their own on one GitHub runner. The machine is then on its fourth one, with its first TCP connection. So a cluster needs one server more than the losses it is to outlive.

**Both in the same instant** is another matter, for then every copy of the memory is gone at once. The machine starts again from its disk once one of its servers is back, as on any virtax. Two things decide how likely that is, and both are in the operator's hands:

| | Why |
| --- | --- |
| Put the two servers on different power, switches and, where the network is fast enough, zones | The 7% that AWS lost in 2012 were in one zone. At Onidel all 17 servers were in one cluster |
| Never let a server end itself because others are slow | At Onidel the watchdogs of healthy servers restarted them. Here a server that hears nothing only holds its machine still, and asks the cluster log |

To outlive both at once takes a third copy. The protocol has the place for it: step 4 would let an answer go only when two servers have it. It would cost a second stream of pages for each machine.

### 17 turns on AWS

One machine, 17 losses and kills in a row, with nobody touching anything in between. It ran on three cloud servers: two that run machines, with nested KVM, and one with virtax's control node, ingress, object storage and the client.

| What happens to the server | Survived | The machine is then on | The client waited, at most |
| --- | ---: | --- | ---: |
| Linux reset at once | **5 of 5** | the other server | 4.0 s |
| Kernel panic | **3 of 3** | the other server | 4.0 s |
| Cut from the network for 20 s | **3 of 3** | the other server | 4.0 s |
| Worker and storage server killed | **2 of 2** | the other server | 4.0 s |
| The same, and started again at once | **2 of 2** | the server it was on | 1.1 s |
| The server that stands by is reset | **2 of 2** | the server it was on | 2.1 s |
| *Control: a reset with nobody standing by* | *0 of 1* | *started cold* | *its connection was reset* |

In all 127,677 answers in order, none wrong. After each turn, with the lost server back and the page cache dropped, every one of them was on the disk, and SQLite's integrity check said `ok`. Of the answers, 2,157 came while a server stood by, and the others after a loss, before the next turn.

**And one that never came back.** At last the server under the machine was terminated through the EC2 API, with no time to shut down. The client waited 4.0 s and went on over the same connection: 51,000 answers in order, and 80,059 of 80,059 lines right on the disk, as the other server reads it. [Data](evidence/2027-01-02-lost-server).

These turns ran on commits 0014 to 0019, before they were released. The release went through its own, which come next.

### The release on AWS: 8 servers lost in a row, two machines at once

The files of [v0.5.1](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.5.1) as anybody downloads them, on three EC2 servers that run machines and a fourth with the control node and the clients. Nobody touched anything in between: [`ninelives guard`](#use-it) had the next server stand by after each loss.

- **Accounts** has 4 processors and 4 GiB, 1.5 GiB of it filled. It answers over one TCP connection, and writes each answer to its disk first.
- **PostgreSQL 17** has 16 sessions, each of which commits one row after the other.

| | What happened | To server | The machines were | And then |
| ---: | --- | --- | --- | --- |
| 1 | Linux reset at once | A | both on A | B and D |
| 2 | Kernel panic | B | B and D | both on D |
| 3 | Cut from the network for 20 s | D | both on D | both on A |
| 4 | Linux reset at once | A | both on A | both on B |
| 5 | Kernel panic | B | both on B | both on D |
| 6 | Cut from the network for 20 s | D | both on D | both on A |
| 7 | **Powered off for good** | A | both on A | both on B |
| 8 | **Powered off for good** | B | both on B | both on D |

**8 of 8 losses survived, by both machines, on their first connections.** 28,285 answers came in order and none was wrong. PostgreSQL has 109,274 commits, which are exactly those that its clients were told of, and its 16 sessions never ended. The client of the accounts waited 4.1 s at most. At the end the filled memory had the same SHA-256, and each of 28,369 lines was on the disk, with its page cache dropped. The last two servers never came back. [Data, and each commit's receipt](evidence/2027-01-03-release).

Two runs came before it, six losses each: [with v0.5.0](evidence/2027-01-03-release/v0.5.0), and [with CI's build of these patches](evidence/2027-01-03-release/tested-build). All twelve were survived, so it is **20 of 20** in all.

### Three losses in a row

These trials ask what happens after the first loss. They ran on GitHub's runners, each worker in a network namespace of its own ¹. The worker had commits 0014 to 0019 and two patches for the test only, so that five workers can share a kernel and so that the stream between them can be compressed. They ran before patches 0021 and 0022, and on [the build of the release](https://github.com/LSUDOKO/nine-lives/actions/workflows/pg-chain.yml) they run with each change.

| | Nobody asks for the next server: [the guard](evidence/2027-01-02-guarded) does | [Under PostgreSQL](evidence/2027-01-02-encoding) | [PostgreSQL over links that damage packets](evidence/2027-01-02-damaged-links) |
| --- | ---: | ---: | ---: |
| Trials, each with three losses | 10 | 10 | 10 |
| Losses survived | **30 of 30** | **30 of 30** | **30 of 30** |
| What went on | 1 TCP connection in each | **480 of 480** open transactions, on their first connections | **480 of 480** open transactions, on their first connections |
| Checked at the end | 39,701 answers, 101,759 disk blocks | 394,680 write receipts | 274,196 of 274,196 rows |
| Slowest | 5.4 s for an answer | 4.10 s for 16 held commits | 5.04 s for 16 held commits |

- **The guard** had half of its trials with 1 processor and 256 MiB, and half with **4 processors and 4 GiB**, 1.5 GiB of it filled and compared by SHA-256 after the third loss. After a loss the machine had nobody standing by for 2.6 s in the median and 24.7 s at the worst.
- **The damaged links** flip one bit in one of 200 packets, both ways, from before the database starts until the end. The servers threw away 11,621 TCP segments for it. Then every heap, index and page checksum was checked.
- **The control:** on stock virtax the same loss left 16 open transactions without progress for 15 s, when the test ended.

### Four faults that only repeated losses show

Losing servers again and again found four faults that no test of one loss would show. Each is mended, and three have a test in virtax's own storage suite that failed before.

| How it showed | What was wrong | Mended in |
| --- | --- | --- |
| SQLite said `malformed`, two losses after the one that did it | A server that came back trusted its own unsynced copy of a layer that the other had closed | [0016](patches/0016-storage-a-lost-server-s-own-copy-of-a-layer-is-not-r.patch) |
| A disk that nobody could open | A worker that came back completed a layer that the other had closed | [0017](patches/0017-storage-a-worker-that-comes-back-completes-no-layer-.patch) |
| A machine that hears and never speaks | The hold of the net was lifted, and no net was told of it | [0018](patches/0018-vmm-a-resume-that-ends-the-hold-of-what-the-nets-sen.patch) |
| The next reader refused a disk: `two segments are its Log segment 169` | A worker that was only cut off could still be granted a place, and write a segment of a layer that the other was closing. Now the sealed segment is the layer's | [0021](patches/0021-storage-what-a-lost-worker-wrote-late-is-no-part-of-.patch) |

**And one that made it fast.** The first rounds went by a clock, so an answer waited up to 40 ms for the next one. Since [0022](patches/0022-worker-a-machine-that-has-nothing-to-send-is-held-le.patch) the monitor says at once when the machine has something to send, and the next round begins then, once the machine ran for three times as long as it was last held. Where a round takes long, it is held no more often than every 40 ms. A machine with nothing to send is held every 240 ms.

| Six trials on GitHub's runners, one processor | Nobody stands by | By a clock, every 40 ms, as in the first version | **As released** |
| --- | ---: | ---: | ---: |
| One question and its answer, asked without a pause, half within | 0.1 ms | 41.0 to 41.2 ms | 17.1 to 19.7 ms |
| The same, 99 of 100 within | 0.1 to 0.2 ms | 42.4 to 45.7 ms | 22.8 to 33.1 ms |
| The same, asked now and then, half within | 0.4 to 0.6 ms | 14.0 to 14.2 ms | 6.8 to 7.5 ms |
| Computing, while nobody asks | 100% | 84 to 89% | 93 to 99% |
| Synced writes of 4 KiB | 100% | 46 to 60% | 63 to 79% |
| Computing, while it is asked without a pause | 100% | 164 to 210% | 123 to 155% |
| Answers in those eight seconds | 55,526 to 87,918 | 195 | 389 to 437 |

Answers come about twice as fast as by a clock, and the machine has more of its processor while nobody asks. By the clock a client gets so few answers that the processor is left to compute. Who wants that instead sets `VIRTAX_STANDBY_QUIET_MS=0` on the worker. v0.5.0 held a machine as long as it ran. Its answers were faster, and it computed much less while it was asked: [both are measured](evidence/2027-01-02-rounds). [Data](evidence/2027-01-03-release/ci).

[The page on the lost server](docs/lost-server.md) has the protocol and the tests in full.

## What it costs

**On one server, next to nothing in speed.** Ten CI runs on virtax 0.1.30, each with four machines on either monitor in turns, and nobody killed:

| Over ten runs, against stock | Mean difference | 95% interval of the mean | Lowest | Highest |
| --- | ---: | ---: | ---: | ---: |
| Disk reads per second | +0.8% | −0.6 to +2.3% | −2.1% | +5.0% |
| Synced disk writes per second | +2.6% | −6.8 to +12.0% | −23.8% | +27.3% |
| Network round trips per second | +3.4% | −0.3 to +7.1% | −3.0% | +12.4% |
| Compute | +0.3% | −2.4 to +3.1% | −8.1% | +7.0% |
| **Time until ready (less is better)** | **+6.0%, 0.08 s** | +0.5 to +11.5% | −5.3% | +20.5% |
| Memory of the monitor | +202 KiB | | +186 KiB | +236 KiB |

The first four have zero within their interval, and single runs are noisy, so a cost of some percent could hide there. The last two are real: a new machine is ready 0.08 s later, and its monitor takes 0.2 MiB more. [What each run printed](evidence/cost-v0.4.0).

**With a second server standing by, much.** One processor and 256 MiB, on AWS:

| Two samples on AWS, one processor and 256 MiB | Nobody stands by | By a clock, every 40 ms, as in the first version | **As released** |
| --- | ---: | ---: | ---: |
| One question and its answer, asked without a pause, half within | 0.4 ms | 41.1 ms | 19.0 to 20.4 ms |
| The same, 99 of 100 within | 0.4 to 0.6 ms | 44.1 to 44.6 ms | 30.2 to 31.8 ms |
| The same, asked now and then, half within | 0.9 ms | 14.0 to 14.1 ms | 8.5 ms |
| Computing, while nobody asks | 100% | 83% | 93 to 95% |
| Synced writes of 4 KiB | 100% | 34 to 36% | 41 to 44% |
| Computing, while it is asked without a pause | 100% | 83 to 87% | 60% |
| Answers in those eight seconds | 19,979 to 20,754 | 195 | 383 to 401 |

A client that asks one thing at a time waits for the other server each time. Many at once do not wait for each other. These two samples ran on CI's build of the same patches, before the release. Each page that the machine writes goes over the network before its answer does. A machine that writes over 64 MiB of memory all the time is the worst case: [it got about 1 round of it done a second, and not 1,107](evidence/2027-01-02-lost-server/cost.txt). [The numbers](evidence/2027-01-03-release/cost.json). A machine without the label takes none of this path.

## How it was built and tested

Each claim has a control on untouched virtax, a harness that anyone can run, and raw data.

| The engineering | |
| --- | ---: |
| Patches to virtax, in its monitor, worker and storage server | 22, with 7,213 lines added |
| Kernel module | 357 lines of C |
| Places at which a build can be told to die, one store apart | 26 |
| Kills in the committed runs | more than 45,000 |
| Folders of evidence, those of failed runs among them | 60 |
| Faults found in virtax, and fixed there | 63, and 56 |
| Faults found in this project's own two-server part by losing servers again and again | 4, each mended |

**The order of the work.** First a proof that can fail: a client that numbers and hashes every answer, and the same kill on untouched virtax. Then the smallest change that survives one kill, and then a thousand in a row. A thousand random kills still miss an instant between two stores, so then came the build that dies there on purpose. Then the keeper was killed, then all of virtax, then the server, then three servers. Each step found faults that the one before it could not, and [the runs that failed](REFERENCE.md#runs-that-failed-and-what-they-mended) are kept with what they taught.

| The same test on | Stock virtax 0.1.30 | Nine Lives |
| --- | --- | --- |
| A kill of the monitor | The machine is gone at the first one | 1,000 of 1,000 in a row |
| A monitor that hangs | The client times out | 100 of 100 recovered |
| A reset of the server | The connection is reset, and the machine starts cold | The same connection goes on |
| A lost worker under 16 open transactions ¹ | No progress in 15 s | All 16 commit on their connections |

<table>
<tr>
<td width="50%"><img src="docs/media/stock.gif" alt="Terminal recording with virtax's own monitor: it is killed once, and the machine is gone"><br><sub><b>virtax's own monitor, killed once.</b> The machine is gone.</sub></td>
<td width="50%"><img src="docs/media/kill.gif" alt="Terminal recording with Nine Lives: the same kill, twice, and the machine keeps answering"><br><sub><b>Nine Lives, the same kill, twice.</b> The machine goes on.</sub></td>
</tr>
</table>

*In words:* on the left virtax's own monitor is killed once. Answer 1,896 never comes, and `vx machine get` says `stopped`. On the right the same kill comes twice. The machine stands still for 24.3 and for 29.1 ms, and the client reaches 9,097 answers in order over one connection.

**A client that cannot be fooled.** One TCP connection, every answer numbered, a hash over all that the machine's memory ever had, and every disk block read back and compared. A proof exits with an error if one of these is off.

| Tests | Pass | Run by |
| --- | ---: | --- |
| The patched monitor, in CI | 332 | `tools/build test` |
| The tool, the harnesses and the archived evidence | 187 | `python3 -m unittest discover -s tests` |
| The website and its data | 37 | `cd site && bun run check` |
| virtax's own suites with the part for two servers, before 0021 and 0022 | 3,087 | `cargo test` |

In the last row one test fails, of the worker's name server. It fails on untouched virtax 0.1.30 too. On GitHub's runners some timing tests of the storage server fail as well, [on untouched virtax](evidence/2027-01-02-storage-suite) in the same way.

**Failures are kept.** The committed runs hold more than 45,000 kills. On the way, earlier builds lost four machines, left one client without answers and miscounted the lives of one machine. Some of what those runs taught:

| Run | What went wrong | What changed |
| --- | --- | --- |
| [fifth](evidence/2026-12-27-fifth) | **A machine was lost at kill 43** | The NMI that KVM would not take back is mended, here and in virtax |
| [sixth](evidence/2026-12-27-sixth) | A device fell silent | The interrupt lost while masked is mended, here and in virtax |
| [places](evidence/2026-12-27-places) | **A machine was lost at a panic** right after it had changed hands | A monitor that fails there ends, and the next one takes over |
| [held](evidence/2027-01-01-held) | **A machine was lost** after nine monitors in a row died within 250 ms each | Nothing in the monitor: this is [what it takes](REFERENCE.md#operating-conditions). The proof no longer runs into it |
| [torn](evidence/2027-01-01-torn-timeout) | **Two monitors had one machine**, and its client timed out. In another run a keeper fell silent, and the machine did not come back | One new monitor at a time, and a keeper that never writes to the log. That the log was the silent keeper's trouble is inferred |
| [one at a time](evidence/2027-01-01-one-at-a-time) | Nothing was lost in 12,400 rounds, but in a later run one takeover took 2 s | A descriptor that was closed by a number the kernel had given away is left alone |
| [full server](docs/real-server.md#the-two-runs-that-failed-first) | With 500 machines the storage pool was full, and one machine's answers could not be read | A bigger pool. The deaths of that run are not counted |

[Every run that failed](REFERENCE.md#runs-that-failed-and-what-they-mended) is there with its data.

## Try it

On an empty Ubuntu 26.04 server with KVM, one command installs virtax, puts Nine Lives in, kills the monitor three times and then monitor and keeper together, and checks a database that was writing all along:

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives && ./try
```

On a server that runs virtax 0.1.30 already, with the files of [the release](https://github.com/LSUDOKO/nine-lives/releases/latest):

```sh
chmod +x virtax-vmm
sudo ./ninelives install virtax-vmm     # running machines go on
sudo ./ninelives renew                  # and get the new monitor, one after the other
sudo ./ninelives undo                   # virtax's own programs are back
```

Without a server, `./try --offline` checks the archived runs again. To run a proof yourself, [build the monitor and start any of them](REFERENCE.md#run-the-proofs-yourself), or fork this repository and start the [prove workflow](.github/workflows/prove.yml).

## Use it

`ninelives` is one Python file with nothing to install. It needs root on the server.

| Command | What it does |
| --- | --- |
| `ninelives status` | Every machine on this server, its monitor, keeper and lives |
| `ninelives watch` | The same, as it changes |
| `ninelives history MACHINE` | Each death: when, how long the machine stood still, how long its disks took, how many new monitors were tried in vain |
| `ninelives kill MACHINE` | Ends its monitor and says what came of it. Refuses if the machine has no keeper |
| `ninelives install FILE` | Loads the kernel module and puts the patched monitor in place. Refuses a build for another release of virtax |
| `ninelives renew [MACHINE...]` | Has machines go on under the installed build, one after the other. Stops at the first that fails, which goes on under the build it had |
| `ninelives hold` | The module alone, after an update of the kernel |
| `ninelives standby FILE` | Puts the patched worker and storage server in place, under running machines |
| `ninelives guard` | Keeps a server standing by for each machine with the label `standby=true`. Runs wherever `vx` does |
| `ninelives undo` | Puts virtax's own programs back, and takes the module away |

<p align="center">
  <img src="docs/media/status.png" alt="ninelives status: six machines with life, monitor, keeper, last death, how long it stood still, and build. The first is in its seventh life and stood still for 28.8 ms." width="100%">
</p>

*In words:* `ninelives status` has a line for each of six machines: its life, monitor, keeper, last death, standstill and build. The first is in its seventh life and last stood still for 28.8 ms, the second is in its second life after 43.7 ms, and four never lost a monitor.

`vx machine exec` talks through the monitor and breaks with it. [`tools/exec`](REFERENCE.md#a-command-that-goes-on) starts a command that goes on: through 50 deaths it typed 8,191,654 bytes and read 1,411,527 back, each line answered once and in order.

## What it needs

| To survive this | have this |
| --- | --- |
| A monitor that is killed, crashes or is replaced | `ninelives install`, and nothing else |
| A monitor that hangs | The same, with [the watchdog](WATCHDOG.md) switched on |
| Monitor and keeper killed in the same instant, and all of virtax at once | The kernel module as well: `ninelives hold` builds it from the kernel's headers |
| The loss of a whole server | virtax on a second server, with the control node, ingress and object storage on a third. The label `standby=true` on the machine, and `ninelives guard`, which has the next server stand by after each loss |

It is for x86-64, and each release is for one release of virtax: this one for 0.1.30. [Operating conditions in full](REFERENCE.md#operating-conditions).

## Prior work

| Work | What it does | What is different here |
| --- | --- | --- |
| [Remus](https://www.usenix.org/conference/nsdi-08/remus-high-availability-asynchronous-virtual-machine-replication), NSDI 2008, and QEMU's COLO | Keep a copy of the machine on a second host. Remus holds output back until the copy has the state | The two-server part does the same inside virtax, with its layered disks, and its cluster log as the judge |
| [Orthus](https://doi.org/10.1145/3297858.3304034), ASPLOS 2019, and [QEMU's `cpr-exec`](https://www.qemu.org/docs/master/devel/migration/CPR.html) | Put a new build under a running machine | The old monitor saves its state there. Here it may be dead |
| [Cloud Hypervisor](https://github.com/cloud-hypervisor/cloud-hypervisor/blob/main/docs/live_migration.md) | Moves a machine to another process on the same host | The process it leaves takes part |
| [ReHype](https://web.cs.ucla.edu/~tamir/papers/vee11.pdf), VEE 2011 | Boots a failed Xen again under its machines | It recovers the hypervisor. Here KVM is well, and a process is replaced |
| [Recovering Device Drivers](https://www.usenix.org/legacy/event/osdi04/tech/swift/swift_html/), OSDI 2004 | A shadow logs requests and plays them to a new driver | It cannot promise exactly once. The journal here names the exit, so a write is made once |
| [Crash-Only Software](https://www.usenix.org/conference/hotos-ix/crash-only-software), HotOS 2003 | Stop by a crash, start by recovery | The thought behind `ninelives renew` |

I found no published work that brings a userspace monitor back in place after it died without warning, with the machine whole. That is a search of some hours and no proof that there is none. Among the entries of this hackathon, [Keepsake](https://github.com/iftikar0016/keepsake) also holds answers until a copy has them, and the freeze test follows its example. [The whole list](REFERENCE.md#prior-work).

virtax did the larger part of the work: its storage server is a process of its own, guest memory has a name in the kernel, and machines can be moved in a versioned format. Nine Lives stands on all three.

## The repository

| Path | What is there |
| --- | --- |
| [`patches/`](patches) | The change to virtax, as twenty-two commits: 0001 to 0012 for one server, 0013 the watchdog, 0014 to 0019 for two servers, 0020 the worker's word on its release, 0021 and 0022 two more for two servers. The parts for one and for two servers are also [branches of a fork](https://github.com/LSUDOKO/virtax) |
| [`kernel/`](kernel) | The kernel module |
| [`ninelives`](ninelives), [`try`](try), [`tools/`](tools) | The operator's tool, the whole thing on an empty server, and the build |
| [`prove/`](prove) | The proofs |
| [`experiments/`](experiments), [`model/`](model) | The losses of servers, [other ways that were tried](REFERENCE.md#beyond-one-server-experiments), and rules in TLA+ |
| [`evidence/`](evidence) | What they showed: JSON, console output, recordings, and the runs that failed |
| [`tests/`](tests) | Tests of the tool and the harnesses, and of the archived evidence |
| [`docs/`](docs) | [Design](docs/design.md), [the real server](docs/real-server.md), [the lost server](docs/lost-server.md), [decisions](docs/decisions.md), [faults found in virtax](docs/found.md), and [a paper](docs/paper/nine-lives.pdf) |
| [`REFERENCE.md`](REFERENCE.md) | Everything on this page at greater length |

## Releases

| Release | For virtax | What it brought |
| --- | --- | --- |
| [**v0.5.1**](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.5.1) | 0.1.30 | A busy machine that is stood by for has much more of its processor, and a round leaves no line in the log |
| [v0.5.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.5.0) | 0.1.30 | A machine outlives its server: `standby` and `guard`. The watchdog |
| [v0.4.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.4.0) | 0.1.30 | The kernel module: a machine outlives a kill of everything that virtax runs |
| [v0.3.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.3.0) | 0.1.25 | Two patches gone, as virtax fixed what they mended |
| [v0.2.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.2.0) | 0.1.23 | Crashes, disks that follow their machine, the 26 places, `tools/exec` |
| [v0.1.1](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.1.1) | 0.1.22 | With [v0.1.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.1.0), the first ones: the keeper and the journal |

## Licence

The patches are under virtax's own licences: PolyForm Noncommercial 1.0.0 with the Virtax Small Company Exception, and Apache-2.0 for the part that virtax has under it. The kernel module is under GPL-2.0. [NOTICE.md](NOTICE.md) says which is which.

Made from scratch for the [virtax holiday hackathon](https://virtax.dev/hackathon), December 2026 to January 2027. It is not part of virtax and not made by boxd.
