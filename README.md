<p align="center">
  <img src="docs/media/banner.png" alt="Nine Lives. Kill it. It goes on. A running virtax machine that survives kill -9 of its own monitor: 4,000 of 4,000 deaths survived, 14.4 ms median standstill, no answer or disk block lost." width="100%">
</p>

<p align="center">
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/prove.yml"><img alt="Proofs on main" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/prove.yml?branch=main&style=for-the-badge&label=proofs&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/check.yml"><img alt="Checks on main" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/check.yml?branch=main&style=for-the-badge&label=checks&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/actions/workflows/try.yml"><img alt="./try on an empty server" src="https://img.shields.io/github/actions/workflow/status/LSUDOKO/nine-lives/try.yml?style=for-the-badge&label=./try&labelColor=000000"></a>
  <a href="https://github.com/LSUDOKO/nine-lives/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/LSUDOKO/nine-lives?style=for-the-badge&color=ff5a36&labelColor=000000"></a>
  <br>
  <a href="evidence/2026-12-28-moved"><img alt="4,000 of 4,000 deaths survived" src="https://img.shields.io/badge/deaths%20survived-4%2C000%20of%204%2C000-ff5a36?style=for-the-badge&labelColor=000000"></a>
  <a href="#unit-tests"><img alt="284 monitor tests pass" src="https://img.shields.io/badge/monitor%20tests-284%20pass-ffb454?style=for-the-badge&labelColor=000000"></a>
  <a href="https://github.com/boxd-sh/virtax/releases/tag/v0.1.30"><img alt="Source for virtax 0.1.30" src="https://img.shields.io/badge/virtax-0.1.30-bfad9f?style=for-the-badge&labelColor=000000"></a>
  <a href="https://virtax.dev/hackathon"><img alt="virtax holiday hackathon" src="https://img.shields.io/badge/virtax-holiday%20hackathon-4a150c?style=for-the-badge&labelColor=000000"></a>
  <a href="#licence"><img alt="Licence: PolyForm Noncommercial and Apache-2.0" src="https://img.shields.io/badge/licence-PolyForm%20NC%20%2B%20Apache--2.0-8a766b?style=for-the-badge&labelColor=000000"></a>
</p>

<p align="center">
  <a href="https://nine-lives.adoranto737.workers.dev"><b>Website</b></a> ·
  <a href="https://nine-lives.adoranto737.workers.dev/runs"><b>Replay all 4,000 deaths</b></a> ·
  <a href="docs/media/demo.mp4"><b>Watch the demo (1m 53s)</b></a> ·
  <a href="#try-it"><b>Try it</b></a> ·
  <a href="#for-judges"><b>For judges</b></a> ·
  <a href="#results"><b>Results</b></a> ·
  <a href="#how-it-works"><b>How it works</b></a> ·
  <a href="docs/design.md"><b>Design</b></a> ·
  <a href="docs/paper/nine-lives.pdf"><b>Paper</b></a> ·
  <a href="docs/paper/nine-lives-deck.pdf"><b>Deck</b></a> ·
  <a href="evidence"><b>Evidence</b></a>
</p>

**The payment went through. The customer never got a reply. Then I killed the VM’s monitor.**

On a second [Virtax](https://virtax.dev) machine I retried payment 9 for 153 cents. The first machine marked it as a duplicate and showed one receipt. I tested retries on both sides of commit, with sudden crashes and planned replacements. **Four missing replies, four payments, no second debit.** [Read the experiment and replay the ledger](docs/author-report.md).

Nine Lives replaces a running VM’s monitor on the same server. A keeper holds its memory and open descriptors while a compatible monitor takes over. The guest can keep its boot, connections and running work. The application still needs durable payment IDs for retries. Nine Lives needs the host, and either a surviving keeper or [the kernel module](#when-nobody-is-left).

**I repeated the payment test and killed both the monitor and its only keeper.** With kernel rescue on Virtax 0.1.30, the same guest survived five paired kills and four planned replacements. The second VM verified nine receipts and balances of 9,099 and 901 cents. Without rescue, the server stopped at the first paired kill. [Replay both runs](evidence/2027-01-01-payment-loss).

**Can I run without the rescue module?** I froze the monitor so it could not replace a dead keeper, killed one of two keepers, then killed the monitor. The guest survived [100 of 100 paired failures on 0.1.25](evidence/2027-01-01-resilience) and [100 of 100 on Virtax 0.1.30](evidence/2027-01-01-port30/#larger-guests-with-no-rescue-module). On 0.1.30 each surviving 4 GiB guest kept one TCP session and verified 1.5 GiB of memory at the end of its run. Without the kernel module below, killing both keepers and the monitor stopped the guest on both versions. This experimental build needs no extra rescue module.

**What if the kills never let it finish?** I kill the monitor, then one or two keepers at their work, and sometimes the new monitor too. On 0.1.30 [the client of a 1,000-round run timed out](evidence/2027-01-01-torn-timeout): a killed keeper had left a new monitor that the next one did not know, and two monitors served one machine for some milliseconds, just as the stalls began. Since [patch 0012](patches/0012-Have-one-new-monitor-at-a-time.patch) the next keeper ends that one first, and [3,400 of 3,400 rounds](evidence/2027-01-01-one-at-a-time) on nine servers were survived, with the same connection, boot and memory count in each, and no disk block read back wrong. A shorter run before the patch [stopped at round 63](evidence/2027-01-01-torn-timeout/#the-shorter-test-also-failed-on-a-second-run) as a keeper fell silent. It [most likely waited for the log's lock](evidence/2027-01-01-torn-timeout/#the-likely-cause-the-logs-lock), which a killed thread had left held. The same patch has a keeper write to that log no more. The 3,400 rounds ran on an earlier form of it, which left out one line of that log and not all.

**The client deadline remains open.** On Virtax 0.1.30 I tested a worker that prepares memory in the order the guest will read it. Across two KVM hosts at 50 requests per second, [the repeat trial](evidence/2027-01-01-sweep/#repeat-with-bounded-retries) cut replies taking at least 100 ms from 569/2,766 to 91/2,770. The worst reply fell from 432.452 to 182.822 ms. This requires a guest page list and remains experimental. [Earlier TCP timer tests](evidence/2027-01-01-port30/#do-earlier-tcp-retries-help-the-application) used a different build.

**What does a busy client see?** In a [two-VM KVM trial](evidence/2026-12-29-load), one TCP connection carried 5,792 timed requests through 30 crashes and 30 planned replacements while the server hashed data and completed 21,380 synced disk writes with readback. During planned replacements, the slowest request took 433 ms with demand paging and 211 ms with two experimental background workers. Even with those workers, every replacement window had a request above 100 ms. Check your application's timeout before scheduling an update.

**What if every process dies at once?** Then a small kernel module of ours, [`ninelives.ko`](kernel/ninelives.c), starts a new keeper in the memory that the dead monitor left. I ended every virtax process on a server with one sweep of `cgroup.kill`, which took at most 9 ms: the worker, the storage server, the control node, the ingress, all monitors and all keepers. Ten times over, both machines went on after 28 to 49 ms, over the same TCP connection. [The runs](evidence/2027-01-01-held) · [How it works](docs/design.md#when-nobody-is-left)

**[Rehearse a live update](#rehearse-a-live-update)** · [See a transfer cross the switch](docs/transactions.md) · [Roll out to one guest first](#a-new-build-of-the-monitor-with-no-draining)

It is a patch to virtax 0.1.30 (the latest release is still for 0.1.25) of twelve commits, a small kernel module that is optional, two small tools, and the proofs on this page. On the way they found four faults in virtax itself. virtax fixed all four in 0.1.24 ([#2419](https://github.com/boxd-sh/virtax/issues/2419), [#2421](https://github.com/boxd-sh/virtax/issues/2421), [#2422](https://github.com/boxd-sh/virtax/issues/2422), [#2448](https://github.com/boxd-sh/virtax/issues/2448)). [58 more](#every-report), found by reading its code, are reported with a test and a mend each.

<p align="center">
  <img src="docs/media/kill.gif" alt="Terminal recording: a client gets thousands of answers over one connection while ninelives kill ends the machine's monitor twice. The machine stands still for 17.7 and 19.1 ms, and the count of answers goes on." width="100%">
  <br><sub><b>A real terminal, in real time.</b> One client, one TCP connection. The monitor is killed twice, the machine stands still for 17.7 ms and 19.1 ms, and the answers go on in order.</sub>
</p>

## Contents

[For judges](#for-judges) · [The problem](#the-problem) · [Results](#results) · [Try it](#try-it) · [Use it](#use-it) · [A command that goes on](#a-command-that-goes-on) · [How it works](#how-it-works) · [When the monitor crashes](#when-the-monitor-crashes) · [Everything that was tested](#everything-that-was-tested) · [What it costs](#what-it-costs) · [Faults found in virtax](#faults-found-in-virtax) · [Runs that failed](#runs-that-failed-and-what-they-mended) · [Limits](#limits) · [Prior work](#prior-work) · [Paper and deck](#the-paper-and-the-deck) · [Run the proofs](#run-the-proofs-yourself) · [Repository](#the-repository) · [Releases](#releases) · [Licence](#licence)

## When would I use this?

| Operator's problem | What to do | What to check before continuing |
|---|---|---|
| A compatible VMM fix is ready while a database is accepting writes. | Update one guest. Have the application probe observe a new committed receipt. | The boot and writer IDs match, balances reconcile, and the client still has its session. [Two-VM transaction test](docs/transactions.md) |
| A CI worker or interactive sandbox has hours of state in memory. | [Keep the command attached](#a-command-that-goes-on) while replacing the monitor. | The same process produces the next expected output. Check the caller's timeout too. |
| A fleet update could strand customers on a faulty candidate. | [Preview the order](#a-new-build-of-the-monitor-with-no-draining), try a canary and set pause and readiness limits. | Stop on fallback, a failed probe or an overrun. Leave the other guests alone. [Six-guest trials](evidence/2026-12-29-readiness) |

Use a patched monitor from the start. A stock guest whose monitor has already died has no keeper. [Load the module](#when-nobody-is-left) if monitor and keeper may be killed together, as by the out-of-memory killer. For a host kernel reboot or physical failure, plan separate failover and backups. A successful handoff does not undo an application bug or protect against a compromised monitor.

## For judges

**What if the payment reply disappears?** The [retry test](docs/transactions.md#what-if-the-customer-never-receives-confirmation) disconnects before and after commit, changes the monitor and checks whether retrying the same ID moves money twice.

**A SQLite transfer started under one monitor and finished under another.** In [the two-VM run](evidence/2026-12-29-transfers/transactions.json), a client held one TCP connection through three monitor kills and two live switches. Five transfers committed and one rolled back. The accounts finished with 9,677 and 323 cents, exactly the original 10,000. [Experiment and controls](docs/transactions.md) · [Guest code](prove/guest/ledger.py) · [Host orchestration](prove/transactions)

**The pause is only part of the cost.** In [two runs of 20 pairs](evidence/2026-12-29-transfers), reading one byte per page across 128 MiB took a median of 439 ms and 249 ms respectively on the first pass after recovery. The immediate repeat took under 1 ms in the median on both runs. Test the application's working set before rolling out a new build to the fleet.

**[Watch the terminal demo](docs/media/demo.mp4)** (1m 53s). Compare a stock failure with two recoveries, then watch a shell job finish and five machines switch builds under load.

**Check the results on a laptop** with Python 3 and Bash. From the checkout, run:

```sh
./try --offline
```

[The verifier](prove/offline) reads [the archived JSON](evidence/2026-12-28-moved), checks both failure controls and recomputes timing percentiles from 4,000 events. It also checks the recorded boot, TCP, disk and upgrade verdicts. This checks internal consistency only. [Run the live SQLite experiment](#try-it) to test your own machine.

**[New KVM experiment](evidence/2026-12-29-prefault)** · Preparing memory mappings before resume reduced median time through two verified 128 MiB sweeps by 48.6% and 57.8% on two hosted runners. The monitor paused longer. This [per-guest option](benchmarks/README.md#trying-the-policy-on-a-disposable-worker) requires an experimental build and stays off by default.

Try a different latency target with `./try --offline --budget-ms 50`. At the default 100 ms, **51 of 1,000 monitor kills** had a client wait over budget. In **28** of those cases the monitor pause was within budget. The client ran in another VM. Each wait is the longest recorded slow request overlapping the kill through 100 ms after standstill, cut off at the next injection. Keeper-only events are excluded. This counts affected recovery windows, not unique requests. Exceeding the target is diagnostic and does not fail the audit.

The same command now reconciles the [two-VM ledger and both memory trials](evidence/2026-12-29-transfers). It checks receipt order, rollback, balances, guest life transitions, randomization order and paired sweep statistics against the archived reports. It cannot authenticate those reports or reproduce their timings on your hardware.

**For a platform team** running long jobs in disposable sandboxes, a monitor update can mean draining every active session. [Preview a staged update](#a-new-build-of-the-monitor-with-no-draining), measure the pause on one guest and decide whether to continue. [Keep a job attached](#a-command-that-goes-on) through the switch. The host and keeper must survive.

| Time | Look at | What it shows |
| --- | --- | --- |
| 1 min | [The recording above](docs/media/kill.gif), and [the same kill on stock virtax](#the-problem) | What changes |
| 2 min | [The replay](https://nine-lives.adoranto737.workers.dev/runs) | Every kill of the run and every answer around it, from the committed data |
| 3 min | [Every virtax process killed at once](#when-nobody-is-left) | A machine whose every process is dead goes on |
| 5 min | [docs/design.md](docs/design.md) | The keeper, the journal, and the write in the middle |
| 2 min | [boxd-sh/virtax#2419](https://github.com/boxd-sh/virtax/issues/2419) | A fault of virtax that these proofs found, with virtax's answer: confirmed, for the net and every disk, on both architectures, and fixed in 0.1.24 |
| 5 min | [Death at 26 places](#death-at-each-of-26-places) | Why "at any instruction" is more than luck |
| 5 min | [patches/](patches) | Twelve commits, each with one purpose |
| 10 min | [`./try`](#try-it) on an empty server | Three monitor kills during SQLite commits |
| Any time | [docs/found.md](docs/found.md) | Four faults of virtax that the proofs met and virtax fixed, and the rest, with the lines and the runs |

**What it does with virtax.** It changes the monitor itself: 40 files, 4,525 lines added and 98 taken away. The new monitor builds the machine with virtax's own `prepare` and `restore`, the code that moves machines between servers. The worker, the storage server, the control plane and virtax's kernel module are as virtax ships them. Our own module is beside them, and only if you load it.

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

The same kill on virtax's own monitor. The next answer never comes, and the machine is `stopped`:

<p align="center">
  <img src="docs/media/stock.gif" alt="Terminal recording on stock virtax: kill -9 of the monitor. Answer 1701 never came, timed out. vx machine get says Phase: stopped." width="100%">
</p>

| | virtax 0.1.25 | With Nine Lives |
| --- | --- | --- |
| The monitor crashes or is killed | The machine is gone | The machine stands still for some tens of ms and goes on |
| Memory and running processes | Lost | Kept |
| Open TCP connections | Lost | Kept |
| A command that runs in the machine | Lost | Kept, and with [`tools/exec`](#a-command-that-goes-on) its input and output too |
| The monitor and everything that guards it are killed at once | The machine is gone | With [the module](#when-nobody-is-left), the machine goes on |
| The storage server dies in the same instant | The machine is gone | The machine goes on, and its disk when the server is back |
| A new build of the monitor | Move each machine away, or restart it | `ninelives renew`, in place |
| A new build that is broken | | The build before it goes on with the machine, and the update stops there |

## Results

> **Read the times as those of this server.** All runs are on GitHub's runners: KVM is nested and the server is shared. On hardware of your own they will differ.

All of this is from [one run](https://github.com/LSUDOKO/nine-lives/actions/runs/52325081580) of 28 December 2026, with the patches that are released as v0.3.0. Each row is one machine that lived through all of its 1,000 deaths.

| What was killed | Survived | Standstill: half within | 99 of 100 within | Longest | Client's wait: half within | 99 of 100 within | Longest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| The monitor | **1,000 of 1,000** | **14.4 ms** | 156.8 ms | 226.7 ms | 30.5 ms | 168.9 ms | 255.8 ms |
| One of four at random: monitor, keeper, the new monitor at its work, or just after | **1,000 of 1,000** | **18.6 ms** | 60.4 ms | 82.0 ms | 59.2 ms | 131.9 ms | 146.6 ms |
| Each new monitor within 3 ms of having the machine | **1,000 of 1,000** | **17.1 ms** | 40.2 ms | 49.2 ms | 61.5 ms | 131.7 ms | 139.7 ms |
| The monitor, by the signal of a fault: SIGSEGV, SIGBUS, SIGILL or SIGABRT | **1,000 of 1,000** | **17.3 ms** | 79.6 ms | 361.7 ms | 32.6 ms | 119.0 ms | 373.9 ms |
| *virtax's own monitor, for comparison* | 0 of 1 | | | | | | |
| *Monitor and keeper in the same instant, without [the module](#when-nobody-is-left)* | 0 of 1 | | | | | | |

<p align="center">
  <img src="docs/media/chart-kills.png" alt="Four scatter charts of 1,000 deaths each, with the standstill of each. The medians are 14.4 ms, 18.6 ms, 17.1 ms and 17.3 ms." width="100%">
</p>

What the four machines did meanwhile, and what they lost:

| | Monitor | Mixed | Young | Crash | Together |
| --- | ---: | ---: | ---: | ---: | ---: |
| Answers over one TCP connection, in order | 135,748 | 236,523 | 228,554 | 145,211 | **746,036** |
| Disk blocks written, read back and compared | 138,358 | 259,363 | 257,625 | 157,888 | **813,234** |
| Steps counted in memory | 17,986,500 | 30,978,000 | 30,255,000 | 19,220,500 | **98,440,000** |
| Answers lost, repeated or out of order | 0 | 0 | 0 | 0 | **0** |
| Blocks that differed | 0 | 0 | 0 | 0 | **0** |
| Boots | 1 | 1 | 1 | 1 | |
| Descriptors of the monitor after the first death, and after the last | 79, 79 | 79, 79 | 79, 72 | 79, 79 | |

<details>
<summary><b>How to read these times</b></summary>
<br>

- **Standstill** is from the kill to the moment the next monitor has the machine. The keeper notices a kill 0.2 ms after the signal in the median.
- **The client's wait** is for the one answer that the kill held up. It is longer than the standstill: the new KVM machine starts with empty page tables. The [paired memory experiment](evidence/2026-12-29-transfers) measures a separate first-access cost. It does not establish how much of this client wait came from page tables.
- In the second row 224 kills hit the keeper alone. The machine does not stand still for those, and a new keeper is made.
- In the third row two monitors die shortly after one another. The standstill is that of the second death, and the wait is for both.
- In the fourth row the time includes the 4.7 ms (median) that the kernel takes to stop a program that crashed, before anybody can hear of it.
- **The disk** comes later than the machine where the storage server still has requests of the dead monitor in hand. In the first row it goes on after 16.7 ms in the median, after 158.6 ms in 99 of 100 and after 229.1 ms at the longest.
- **The tail** is in one stage. 30 of the 4,000 deaths took more than 100 ms, 23 of them in the first row and 7 in the fourth. In each of the 30 the time went between the keeper's work and the first order that the new process hears, where the kernel starts that process: 90 to 353 ms. That stage is not measured by itself but is what the logs leave over; each death was noticed within 8.1 ms. In the median of the first row it is 2.9 ms, and the other stages took no longer than they do otherwise. It is not new with virtax 0.1.25: of 1,000 killed monitors in each of two older runs, [one](evidence/2026-12-27-thousand) had 11 such deaths and [the other](evidence/2026-12-27-clock) 16, and the run behind v0.2.0 had none. It varies from job to job. I suspect the shared host, and have not shown it: both slow jobs ran on an AMD EPYC 9V74, and so did the bigger machine of this run, which had none.
</details>

<p align="center">
  <img src="docs/media/proof-kills.png" alt="Console output of prove/kills: 1,000 kills, 1,000 survived, and nine checks that say ok" width="100%">
  <br><sub>What the proof itself printed: <a href="evidence/2026-12-28-moved/console/kills-monitor.txt">whole output</a>, <a href="evidence/2026-12-28-moved/nine-monitor.json">each kill as JSON</a>. The pictures of terminals on this page are drawn from such output and from <a href="evidence/2026-12-27-recorded-again">recorded sessions</a>, which are of v0.2.0.</sub>
</p>

<p align="center">
  <img src="docs/media/film-thousand.gif" alt="From the film: a bar for each of 1,000 kills, and the words 1,000 of 1,000" width="720">
  <br><sub>1,000 kills in the project's film, which is of v0.2.0: a bar for each, drawn from <a href="evidence/2026-12-27-crashes">that run's data</a>.</sub>
</p>

### When nobody is left

One kill may take the monitor and its keeper together: that of their control group, or the kernel's own when the host is short of memory. With [`kernel/ninelives.c`](kernel/ninelives.c) loaded, the machine goes on all the same. The module holds the memory and the descriptors that the last process leaves, and has the kernel make the next keeper in them. [How it works](docs/design.md#when-nobody-is-left).

```sh
sudo ./ninelives hold                 # Builds it for the kernel that runs, and loads it. undo takes it away.
```

[One run](https://github.com/LSUDOKO/nine-lives/actions/runs/53109849305) of 1 January 2027. Each row is one machine that lived through all of its deaths:

| What was killed | Survived | Standstill: half within | Longest | Client's wait: half within | Longest |
| --- | ---: | ---: | ---: | ---: | ---: |
| Monitor and keeper, one right after the other | **100 of 100** | 19.2 ms | 127.4 ms | 35.8 ms | 139.1 ms |
| Both by the kernel in one step (`cgroup.kill`) | **100 of 100** | 13.4 ms | 22.4 ms | 24.1 ms | 41.6 ms |
| Both by the kernel's out-of-memory killer, set off by hand | **40 of 40** | 31.4 ms | 46.5 ms | 58.6 ms | 100.4 ms |
| The monitor, then the keeper at its work, and at times the next monitor or keeper too | **100 of 100** | 19.4 ms | 125.0 ms | 39.4 ms | 139.8 ms |
| One of four at random, as above | **100 of 100** | 16.0 ms | 76.0 ms | 43.1 ms | 137.8 ms |
| *Monitor and keeper, without the module* | 0 of 1 | | | | |

[`prove/everything`](prove/everything) goes further: it ends every process that virtax has on the server, two machines' monitors and keepers with the rest. In 10 of 10 rounds both machines went on, after 28.0 to 48.8 ms. virtax itself was back after 5 to 46 s, for systemd waits longer before each start. Meanwhile one machine had asked the other 90,059 questions over one TCP connection, the slowest answer took 84.8 ms, and none was lost. The boot was the same, and each of 15,985 disk writes read back right.

What it asks of you: the kernel's headers on the server, a build for each new kernel, and no Secure Boot, or a key of your own to sign it with. It is newer than the rest of this page and has had far fewer kills. [Runs, and the ones that failed](evidence/2027-01-01-held).

## Try it

Without KVM, run `./try --offline` from this checkout to [check the archived experiments](#for-judges).

For a **live run**, use a disposable Ubuntu 26.04 x86-64 host with `/dev/kvm` and passwordless sudo. Setup installs virtax if missing, configures SSH and networking on a fresh server, and replaces the monitor.

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
./try
```

A [SQLite writer](prove/receipts.py) commits numbered receipts with WAL and full synchronization. The script kills the monitor three times. Before the first kill and after each recovery it reads a consistent snapshot, checks SQLite integrity and verifies every receipt number and amount. A different boot or writer ID, missing row or stalled count fails the run. The writer stops adding rows at 100,000.

### Rehearse a live update

On a fresh disposable host meeting the requirements above, install `binutils` for `strip` and run the following from this checkout.

```sh
./try --maintenance
```

In the [recorded KVM run](evidence/2026-12-29-maintenance), the same writer advanced from 156 to 189 to 221 consecutive receipts. The VM paused for 12.965 ms on the way to the candidate and 14.012 ms on the way back.

A simulated checkout service records sales in SQLite. The demo installs a stripped copy of the same patched binary, renews just that VM, then switches it back to the original. This exercises a real executable change without claiming compatibility with an arbitrary release. It checks the running executable after each switch.

The [guest probe](prove/guest/receipt_ready.py) opens the ledger read-only and waits for another valid receipt from the same writer. It runs before and after each switch. A database that still answers reads but has stopped writing fails this test. The host also checks the guest boot, writer ID, every receipt and SQLite integrity. The 5 s pause and 10 s readiness cutoffs are test limits. Choose your own limits from measured client timeouts.

If a check fails, the demo stops. Inspect `sudo ./ninelives history MACHINE` before continuing. The installed binary may still be the candidate. To return a healthy test guest to the original patched build, run `sudo ./ninelives install out/virtax-vmm` followed by `sudo ./ninelives renew MACHINE`. Use the full test machine ID. Reverting a monitor does not roll back committed data.

The guest stays up for inspection. The printed cleanup commands remove its disks and restore the stock monitor. They leave the cluster and host configuration in place. [Live run with 724 SQLite receipts](evidence/2026-12-29-transfers/try.txt) · [Live CI workflow](.github/workflows/try.yml)

### Which build should I use?

On a fresh server, `./try` pairs the downloaded monitor with the Virtax version it declares. The published Nine Lives v0.3.0 binary targets Virtax 0.1.25. To test the current source on Virtax 0.1.30, run `tools/build` before `./try`. The demo reuses the executable in `out/`. On an existing server the installer refuses a mismatched monitor.

### On a server that runs virtax 0.1.25 already

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
curl -fsSLO https://github.com/LSUDOKO/nine-lives/releases/download/v0.3.0/virtax-vmm
sudo ./ninelives install virtax-vmm   # New machines run on it. Those that run now are left alone.
sudo ./ninelives undo                 # Puts virtax's own monitor back.
```

On a Virtax 0.1.30 server use `tools/build` and `sudo ./ninelives install out/virtax-vmm` instead.

## Use it

`ninelives` is one Python file with nothing to install. It needs root, for the monitors are root's.

| Command | What it does |
| --- | --- |
| `ninelives status` | Every machine on this server, its monitor, keeper and lives |
| `ninelives watch` | The same, as it changes |
| `ninelives history MACHINE` | Each death: when, how long the machine stood still, how long after it its disks went on, how many new monitors were tried in vain |
| `ninelives kill MACHINE` | Ends its monitor with SIGKILL, and says what came of it. Refuses if the machine has no keeper |
| `ninelives install FILE` | Puts a patched `virtax-vmm` in the place of the one that is there. It refuses one that is for another release of virtax than the server runs, unless you say `--anyway` |
| `ninelives renew [MACHINE...]` | Has machines go on under the build that is installed now, one after the other |
| `ninelives hold` | Builds and loads [the kernel module](#when-nobody-is-left). Machines that start or are renewed from then on also outlive one kill of monitor and keeper |
| `ninelives undo` | Puts virtax's own `virtax-vmm` back, and takes the module away |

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
  <img src="docs/media/renew.gif" alt="Terminal recording: ninelives install, then ninelives renew. Five machines go on under the new build after 21.8, 28.7, 21.1, 21.7 and 37.6 ms, while a client keeps getting answers." width="100%">
  <br><sub>Five running machines get a new build. The client's connection to the first of them holds.</sub>
</p>

Use the CLI from this checkout after installing a new patched build. The example uses a 100 ms pause budget. Choose one that fits the application.

```sh
sudo ./ninelives renew --dry-run --json           # ordered IDs, no signals
sudo ./ninelives renew --limit 1 --max-pause-ms 100
sudo ./ninelives status
```

Check the first machine’s application and `sudo ./ninelives history MACHINE`. **Only if healthy**, run `sudo ./ninelives renew --max-pause-ms 100` to continue with outdated monitors. Naming machines explicitly forces renewal in the given order, even for current builds.

**Concurrent operators.** A host-wide advisory lock at `/run/ninelives.lock` covers each install, undo, kill or renewal command, including guest checks. A competing change exits immediately. Status, history and dry runs remain available and may show an intermediate state. Leave the file in place. Linux releases the lock when the process exits. After an interrupted rollout inspect status and history before retrying, since a handoff may still be completing. Separate commands have separate locks. Other tools, older clients and hosts with independent /run mounts do not participate.

The CLI checks the batch for live monitors and keepers and rechecks identity before signaling. A pause over budget, an unexpected recovery or a fallback stops the rollout with a nonzero exit. The budget measures monitor standstill after the fact. Client waits can be longer. Completed renewals stay in place. To revert them, install the prior compatible patched binary and renew the affected machines.

#### Stop when the application fails

When `vx` is available to the operator, add `--guest-check /opt/ready`. Nine Lives runs the executable **inside each Linux guest** with one argument, `before` or `after`, and compares the guest boot IDs. Use a read-only check that exits zero only when the service is ready. A missing command, failed check, changed boot, or 20-second timeout stops the batch. The guest needs `sh`, `cat` and the probe. The host needs a trusted `vx` on root's PATH and access to the same cluster.

```sh
sudo --preserve-env=VIRTAX_API,VIRTAX_API_KEY ./ninelives renew --guest-check /opt/ready --max-ready-ms 1500 --limit 1
```

Use `--max-ready-ms` with a guest check to stop a rollout even when the monitor pause is short. The host measures from just before handoff through the successful after-check and identity verification, including CLI overhead. The before-check is excluded. The 1,500 ms example is a stop condition for the next machine, not a timeout or a measurement of external client latency. Choose a probe that touches the working set your clients need.

[The renewal experiment](prove/renew) checks that the guest's TCP service still answers and a fresh synced write reads back correctly. If the after-check fails, the changed guest stays on the new build for investigation. A dry run never invokes a guest command.

An update takes the way of a death, so each kill proves it as well. If the new build cannot take a machine on, the machine goes on under the build it had, and `renew` leaves the others alone.

[Two later trials checked every guest](evidence/2026-12-29-readiness). The slowest of twelve forward handoffs took 1,414 ms through verification, including a guest service query and synced file check. The largest recorded standstill was 1,246 ms.

**With the guest check on the canary**, [all six machines switched builds and back](evidence/2026-12-29-transfers/upgrade.json). One initial pause reached 454 ms. The experiment used a 5,000 ms cutoff, so it continued. The 100 ms example above would have stopped the batch.

### Keep checking the canary

A guest can pass its first check and fail later. After renewing one guest, copy its full ID and new life number from `ninelives status`. For example, if the canary is on life 2, continue with the other outdated guests using

```sh
sudo --preserve-env=VIRTAX_API,VIRTAX_API_KEY ./ninelives renew \
  --guest-check /opt/ready --canary mch_REPLACE_WITH_FULL_ID@2
```

The canary must be outside the selected batch. Before each signal and once at completion, the CLI runs the canary's `after` probe again. Use an idempotent check. It checks the installed executable, life, monitor and keeper before and after each probe and compares boot IDs from the first probe in this command onward. Dry runs check the selection and life only. Canary checks add wall time outside each target's readiness budget.

A failure exits nonzero. Check history before retrying, even if the final check failed after every guest changed. Completed operations remain in place. Checks sample health at boundaries. They cannot detect every transient failure or prevent changes between a check and a signal.


**From the release before.** Six machines at work under Nine Lives v0.2.0 on virtax 0.1.23 went on under this build on virtax 0.1.25, after 20.3, 20.4, 22.1, 23.8, 27.1 and 115.5 ms, then back to the old build, and on to the new one again. None was started again, and none lost a block of its disk. CI does this for each change ([data](evidence/2026-12-28-moved/upgrade.json)).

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
  <br><sub>Drawn from <a href="evidence/2026-12-28-moved/stages.json">stages.json</a>, which <a href="docs/media/src/stages.py">stages.py</a> reads from the monitors' own log.</sub>
</p>

<table>
<tr>
<td width="50%"><img src="docs/media/film-keeper.gif" alt="From the film: the keeper, a small lamp, next to the monitor, a large one, with clone(CLONE_VM | CLONE_FILES) above"><br><sub><b>The keeper.</b> A second process in the same memory. From the film.</sub></td>
<td width="50%"><img src="docs/media/film-kill.gif" alt="From the film: the monitor goes out and another comes on, slowed 195 times, standing still for 17.7 ms while its client waited 37.3 ms"><br><sub><b>One kill, slowed 195 times.</b> The times are those of the recording above.</sub></td>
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
| [`prove/kills`](prove/kills) | Kills the monitor, the keeper or the new monitor of a machine that counts, writes its disk and answers | 4,000 of 4,000 survived, 10 checks each |
| [`prove/points`](prove/points) | Has the monitor die at each of 26 named places, in four ways | 237 deaths survived, nothing made twice or lost |
| [`prove/kills --cpus 4 --memory 4G --fill 1536`](prove/kills) | Kills the monitor of a bigger machine, with memory written before and read back after | 1,000 of 1,000 survived, the memory as it was |
| [`prove/kills --target storage`](prove/kills) | Kills the monitor and the storage server at once, with writes of the disk in flight | 60 of 60 survived, no block lost |
| [`prove/kills`](prove/kills) with [the module](#when-nobody-is-left) | Kills monitor and keeper together, in five ways | 440 of 440 survived |
| [`prove/everything`](prove/everything) | Ends every process of virtax on the server at once, under two machines | Both went on, 10 of 10 times |
| [`prove/stream`](prove/stream) | Types to a command in the machine through 50 deaths | Every byte right, both ways |
| [`prove/shapes`](prove/shapes) | Kills after, and in the middle of, what is done to a machine | 15 of 15 |
| [`prove/renew`](prove/renew) | Puts a new build under machines that work, then a broken one | All went on; the broken build was given up at the first |
| [`prove/renew --back`](prove/renew) | From v0.2.0 on virtax 0.1.23 to this build, back, and on again | All went on |
| [`prove/shrink`](prove/shrink) | Gives a machine processors and takes them back. Kills nothing | Stock: 1 of 16 tries failed. Patched: 0 of 16 |
| [`prove/cost`](prove/cost) | Measures a machine that nobody kills, on both monitors in turns | [No steady cost in speed, 0.2 MiB of memory](#what-it-costs) |
| [`prove/probes`](prove/probes) | Asks the kernel alone, with no virtax: does a KVM machine outlive a kill of any of its holders? | Passes |
| [`./try`](try) | The whole way on an empty server | Passes on the released build |
| [Unit tests](#unit-tests) | The monitor, the tool, the website | 284, 14 and 37 pass |

### Death at each of 26 places

A kill from outside hits whatever instruction the monitor happens to be at, and might never hit the few that lie between two stores. So the patch names 26 places where something is half done: before an exit is marked as served, after a part of the journal is written and before it is in use, before a new monitor says that the machine is its own. A build for this proof alone can be told to die at each.

`prove/points` does so by SIGKILL, by a bad address, by `abort` and by a panic, while four processors write to and read from a device that counts how often. Each processor knows what the count must be.

<p align="center">
  <img src="docs/media/proof-points.png" alt="Console output of prove/points: how many deaths there were at each of the 26 places, and six checks that say ok" width="100%">
  <br><sub><a href="evidence/2026-12-28-moved/console/points.txt">Output</a> · <a href="evidence/2026-12-28-moved/points.json">JSON</a></sub>
</p>

237 deaths, 2 to 28 at each place, all survived: no write made twice, none lost. It found one fault that 4,000 kills had not: [a panic in the instant after the machine changed hands](#runs-that-failed-and-what-they-mended).

### A bigger machine

The four machines above have 2 processors and 512 MiB. This one has 4 processors and 4 GiB, and 1.5 GiB of its memory were written with random bytes before the first kill. All 1,000 deaths were survived, with a median standstill of 18.0 ms, 31.6 ms in 99 of 100 and 41.6 ms at the longest. After the last one the machine read the 1.5 GiB back, and their digest was the same ([data](evidence/2026-12-28-moved/nine-big.json)).

### With the storage server gone as well

virtax's storage server is a process too. [`prove/kills --target storage`](prove/kills) killed it and the monitor at once, 60 times, while the machine wrote to its disk. The machine went on after 14.9 ms in the median, 21.7 ms at the longest, and its disk when the new storage server was up, 553.1 ms after the death in the median. 12,164 blocks were read back, none of them wrong ([data](evidence/2026-12-28-moved/nine-storage.json)).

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

[Output](evidence/2026-12-28-moved/console/shapes.txt) · [JSON](evidence/2026-12-28-moved/shapes.json)

</details>

### A new build, and a broken one

Six machines at work went on under a new build after 36.0, 54.5, 82.0, 89.9, 180.3 and 364.9 ms. None was started again, and none lost a block of its disk. Then a build that cannot run was installed. The first machine went on under the build before it, and the others were left alone.

<details>
<summary><b>The whole output</b></summary>
<br>
<p align="center">
  <img src="docs/media/proof-renew.png" alt="Console output of prove/renew: seven machines renewed, then a broken build is given up at the first machine, and four checks say ok" width="100%">
  <br><sub>The seventh machine is the client that asks. <a href="evidence/2026-12-28-moved/console/renew.txt">Text</a> · <a href="evidence/2026-12-28-moved/renew.json">JSON</a></sub>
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
| The patched monitor | 284 pass in CI. 83 more need `/dev/kvm` and are left out there, as virtax marks them. The patches add 28: 26 run in CI, and two, for an interrupt masked as its monitor died and for a disk that is still to come, are run by hand | `tools/build test` |
| `ninelives`, the tool | 14 pass | `python3 tests/test_ninelives.py` |
| The website and its data | 37 pass | `cd site && bun run check` |

<details>
<summary><b>The tests of the patches, as CI printed them</b></summary>
<br>
<p align="center">
  <img src="docs/media/proof-tests.png" alt="Console output of the unit tests of the patches. In all 284 passed, 0 failed, 83 ignored" width="100%">
  <br><sub><a href="evidence/2026-12-28-moved/console/unit-tests.txt">All of them</a></sub>
</p>
</details>

## What it costs

A machine that nobody kills pays 0.2 MiB more memory for its monitor, in every run (182 to 249 KiB). For speed no steady cost shows, but the runs are noisy:

<p align="center">
  <img src="docs/media/chart-cost.png" alt="The patched monitor against stock over nine runs of the patches of v0.2.0. Mean differences: disk reads +1.2%, synced writes +1.2%, network round trips -2.0%, compute -0.9%, time until ready +3.3%. Single runs spread from -23% to +19%." width="100%">
</p>

| Over nine runs | Mean difference | Lowest | Highest |
| --- | ---: | ---: | ---: |
| Disk reads per second | +1.2% | −0.3% | +4.9% |
| Synced disk writes per second | +1.2% | −22.7% | +18.2% |
| Network round trips per second | −2.0% | −6.7% | +1.3% |
| Compute | −0.9% | −8.2% | +3.2% |
| Time until ready (less is better) | +3.3% | −18.2% | +19.1% |

These are all nine CI runs that finished with the patches of v0.2.0, each with four machines of either kind in turns. One run has synced writes 23% slower, another 18% faster. So a cost of some percent could hide there, most likely in the time until a machine is ready. The data is in [evidence/cost-v0.2.0](evidence/cost-v0.2.0). Five runs with the patches of v0.3.0 show no steady cost either: disk reads +1.9%, synced writes −2.6%, network round trips 0.0%, compute −2.3% and time until ready +1.2% in the mean, with zero within the 95% interval of each, 167 to 266 KiB more memory, and again a wide spread, up to 28% either way for a single run ([data](evidence/cost-v0.3.0)). An earlier version of this page gave the means of 18 runs of older builds, which are in [evidence/all-runs](evidence/all-runs).

## Faults found in virtax

### Every report

As of 1 January 2027: 62 reports. virtax has closed 56 of them as completed, and six are open. The table has the first 25 as they stood on 28 December; [`upstream/`](upstream) has the text and the tests of the later ones. [All of them on GitHub](https://github.com/boxd-sh/virtax/issues?q=is%3Aissue+author%3ALSUDOKO).

| Report | Fault | State |
| --- | --- | --- |
| [#2419](https://github.com/boxd-sh/virtax/issues/2419) | An interrupt raised while its vector is masked is lost | Fixed in 0.1.24 |
| [#2421](https://github.com/boxd-sh/virtax/issues/2421) | A dead monitor's storage session can delete the next one's socket | Fixed in 0.1.24 |
| [#2422](https://github.com/boxd-sh/virtax/issues/2422) | An NMI that KVM says as an exception cannot be set again | Fixed in 0.1.24 |
| [#2448](https://github.com/boxd-sh/virtax/issues/2448) | A storage server killed while it makes a file of a log leaves a volume that is never served again | Fixed in 0.1.24 |
| [#2817](https://github.com/boxd-sh/virtax/issues/2817) | `vx machine exec --input` and `vx machine tunnel` stand still when much data goes both ways | Confirmed, being mended by virtax |
| [#2818](https://github.com/boxd-sh/virtax/issues/2818) | A signal never reaches a command that is not reading its input | Confirmed, being mended by virtax |
| [#2819](https://github.com/boxd-sh/virtax/issues/2819) | `join_again` and `joinAgain` lose the end of a command's input | Confirmed, being mended by virtax |
| [#2820](https://github.com/boxd-sh/virtax/issues/2820) | A guest's `ethtool -L` never returns | Confirmed, being mended by virtax |
| [#2821](https://github.com/boxd-sh/virtax/issues/2821) | A disk grown while its storage server restarts keeps its old size in the machine | Confirmed, being mended by virtax |
| [#2822](https://github.com/boxd-sh/virtax/issues/2822) | A save of memory tried again after one failed write starts over | Confirmed, being mended by virtax |
| [#2843](https://github.com/boxd-sh/virtax/issues/2843) | A request that the object store timed out, HTTP 408 or S3's 400 RequestTimeout, is taken for a refusal and not asked again | Open, mend offered |
| [#2844](https://github.com/boxd-sh/virtax/issues/2844) | At a short pool, a loan with one header that cannot be written leaves the rest of its places held: the reserve drains and the disk stops being pushed | Open, mend offered |
| [#2845](https://github.com/boxd-sh/virtax/issues/2845) | The cookies of an HTTP/2 request go on to the machine as several Cookie fields: an app behind an http host can lose the session cookie | Open, mend offered |
| [#2846](https://github.com/boxd-sh/virtax/issues/2846) | TypeScript SDK: an exec that is given up answers code 128 and part of the output, as if the command had ended | Open, mend offered |
| [#2847](https://github.com/boxd-sh/virtax/issues/2847) | A disk that is grown while it is still made from its image is answered with the new size, and has the image's size once it is made | Open, mend offered |
| [#2848](https://github.com/boxd-sh/virtax/issues/2848) | The ingress cuts a download short when the caller stops reading for more than 60 s near its end | Open, mend offered |
| [#2849](https://github.com/boxd-sh/virtax/issues/2849) | A memory shrink asked a second time, and again not given up whole by the guest, leaves the record at what was asked and not at what the machine has | Open, mend offered |
| [#2850](https://github.com/boxd-sh/virtax/issues/2850) | vx exits 0 and says nothing when its output cannot be written, as on a full disk: vx machine fs read m /srv/dump.sql > dump.sql leaves no whole file | Open, mend offered |
| [#2851](https://github.com/boxd-sh/virtax/issues/2851) | TypeScript SDK: a signal that is aborted already is not looked at: the call is made, and a follow or a wait under it does not end | Open, mend offered |
| [#2852](https://github.com/boxd-sh/virtax/issues/2852) | ssh -L 5173:localhost:5173 through a gateway is refused when the server in the machine listens on ::1 only | Open, mend offered |
| [#2853](https://github.com/boxd-sh/virtax/issues/2853) | A draining worker stays draining when the last machine on it leaves before it ran there, as when its start is given up | Open, mend offered |
| [#2854](https://github.com/boxd-sh/virtax/issues/2854) | A host service whose registry does not answer while the worker starts keeps its old image until the worker is started again | Open, mend offered |
| [#2855](https://github.com/boxd-sh/virtax/issues/2855) | A machine started from a point, or renamed, loses every other 127.0.0.1 line of its /etc/hosts | Open, mend offered |
| [#2856](https://github.com/boxd-sh/virtax/issues/2856) | virtax.worker.cpu.busy counts the time spent running machines twice: a host that is half idle is shown as 67% busy | Open, mend offered |
| [#2857](https://github.com/boxd-sh/virtax/issues/2857) | Certificates for example.com and &#42;.example.com that are issued at the same time by dns-01: the first to be proven deletes the other's proof | Open, mend offered |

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

At the last count the committed runs held 19,619 deaths on the patched monitor. Four machines were lost, one left its client without answers, and one miscounted its lives. All but one of these are mended. The silent keeper of the run `torn` is likely mended: what it waited for is inferred, and nobody saw it.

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
| [held](evidence/2027-01-01-held) | **A machine was lost at the third kill of the run that kills the keeper at its work.** The proof had killed nine monitors in a row within 250 ms each, the bound under [Limits](#limits). Killed for want of memory, the machines went on, but systemd stops a service of which a process is killed so, and with the worker gone the proof could ask nothing more | The proof kills the keeper and not one young monitor after the other. Killed for want of memory, monitor and keeper are in a control group of their own |
| [upgrade](https://github.com/LSUDOKO/nine-lives/actions/runs/53109849305) | The upgrade from v0.2.0 was refused before it began: virtax's connection into the first machine had timed out, still under the old monitor. The cause is not known. It passed in the run before with the same tools | Nothing yet |
| [clocks](evidence/2027-01-01-clocks) | All 100 machines lived on, but the proof could not match its kills to the client's slow answers: one server's clock of the day had jumped by 0.29 s during the run | The proof goes by clocks that nobody sets |
| [outside](evidence/2027-01-01-outside) | After a kill of every process, two machines went on outside their control group: systemd may take it away before the new keeper is in it. In the same run a check in a guest took 10.8 s after a renewal, over its limit, and the renewal stopped there. The cause of that is not known | The keeper makes the group again, and the proof looks at the group and its limits after each round |
| [main, first try](https://github.com/LSUDOKO/nine-lives/actions/runs/52099097519/attempts/1) | **The job that kills the storage server with the monitor never ended.** Its runner stopped answering during the proof and left no log, so the cause is not known: it may be GitHub's, or the kills may have hung the host. The same job ran again and passed in four minutes, as it had in the five runs before it | The commands of that proof have a limit now, and so has its step, so that a proof that hangs fails and leaves its logs |
| [torn](evidence/2027-01-01-torn-timeout) | The keeper is killed at its work, again and again. **In one run two monitors had the machine at once, and its client timed out** after 293 s. In another a keeper fell silent at kill 63 and the machine did not come back | Patch 0012: one new monitor at a time, and a keeper that never writes to the log, whose lock a killed thread may have left held. That this was the silent keeper's trouble is an inference. The proof now says what each process waits on if it happens again |

[evidence/README.md](evidence/README.md) tells of all of them.

## Limits

What ends a machine still:

- **Monitor and keeper killed in the same instant, without [the kernel module](#when-nobody-is-left).** So also the kernel's out-of-memory killer, which kills all that share a memory.
- **The host's kernel.** A server that crashes takes its machines with it.
- **Nine monitors in a row that live less than 250 ms each.** Then the machine itself is what kills them.
- **A death while the machine is being made or restarts itself.** It does not run at that moment.

What a machine loses at a death: open connections over vsock, such as `vx machine exec` (not [`tools/exec`](#a-command-that-goes-on)), and console output that was not passed on yet. An order that was under way, such as a resize, may have to be given again.

A guest that can crash its monitor gets a new one each time, so it may try more often than on stock virtax. Only x86-64 is supported. Match the server to the [monitor build](#which-build-should-i-use).

## Prior work

What was read for this, and how each differs. Every title was checked at the link on 27 December 2026.

**A hypervisor or monitor that fails under its machines**

| Work | What it does | How Nine Lives differs |
| --- | --- | --- |
| Le and Tamir, [ReHype: Enabling VM Survival Across Hypervisor Failures](https://web.cs.ucla.edu/~tamir/papers/vee11.pdf), VEE 2011 | Boots a failed Xen again under its running machines | It recovers the hypervisor in the kernel's place. Here the kernel and KVM are well, and a process is replaced |
| Zhou and Tamir, [Fast Hypervisor Recovery Without Reboot](http://web.cs.ucla.edu/~tamir/papers/dsn18.pdf), DSN 2018 | Sets Xen back to a quiet state without booting it | The same layer as ReHype |
| Depoutovitch and Stumm, [Otherworld: Giving Applications a Chance to Survive OS Kernel Crashes](https://www.eecg.toronto.edu/~stumm/Papers/Depoutovitch-EuroSys10.pdf), EuroSys 2010 | Boots a second kernel after a crash and gives the processes back to it | The same thought one layer down: a helper that outlives the failure reads the state out and hands it on |
| Cully et al., [Remus: High Availability via Asynchronous Virtual Machine Replication](https://www.usenix.org/conference/nsdi-08/remus-high-availability-asynchronous-virtual-machine-replication), NSDI 2008 | Keeps a copy of the machine on a second host | It survives the loss of a host, at the price of a second host. Nine Lives does not, and needs none |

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
sudo ./ninelives install out/virtax-vmm
sudo -E env "PATH=$PATH" python3 prove/kills --kills 1000 --target mixed
sudo ./ninelives hold                 # From here on with the kernel module.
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
| [`patches/`](patches) | The change to virtax, as twelve commits |
| [`kernel/`](kernel) | The optional kernel module, under GPL-2.0 |
| [`ninelives`](ninelives) | The operator's tool |
| [`try`](try) | The whole thing on an empty server |
| [`tools/`](tools) | Builds the monitor from virtax's source; installs virtax on one server; `tools/exec` |
| [`prove/`](prove) | The proofs |
| [`evidence/`](evidence) | What they showed: JSON, console output, recordings |
| [`docs/`](docs) | [Design](docs/design.md), [decisions](docs/decisions.md), [faults found](docs/found.md), the pictures of this page with [the script that draws them](docs/media/src/make.py), and [the paper and the deck](docs/paper) |
| [`site/`](site), [`brand/`](brand) | The website, and the marks |

<details>
<summary><b>The twelve commits</b></summary>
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
| [0012](patches/0012-Have-one-new-monitor-at-a-time.patch) | +139 −11 | Ends the new monitor that a killed keeper started, and waits until it is gone, before another is started. Keeps a keeper from the log of the dead monitor |

</details>

## Releases

Patches 0011 and 0012 and the kernel module are newer than the latest release. Until the next one, `tools/build` makes that monitor.

| Release | What is in it |
| --- | --- |
| [**v0.3.0**](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.3.0), the latest | For virtax 0.1.25. Two are gone, as virtax fixed what they mended, and a machine that is paused as its monitor dies does not count the pause. `ninelives install` refuses a build for another release |
| [v0.2.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.2.0) | For virtax 0.1.23. Crashes, writes that crash a monitor, disks that follow their machine, the 26 places, and `tools/exec` |
| [v0.1.1](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.1.1) | For virtax 0.1.22. The list of deaths is safe from a kill right after the takeover, and the standstill is counted from the kill |
| [v0.1.0](https://github.com/LSUDOKO/nine-lives/releases/tag/v0.1.0) | The first one |

Each has `virtax-vmm` for x86-64 Linux, the tool, `SHA256SUMS` and the licences. CI builds them from the tag.

## Licence

The patches are under virtax's own licences: PolyForm Noncommercial 1.0.0 with the Virtax Small Company Exception, and Apache-2.0 for the part that virtax has under it. [NOTICE.md](NOTICE.md) says which is which.

Nine Lives was made for the [virtax holiday hackathon](https://virtax.dev/hackathon), from 27 December 2026 on. It is not part of virtax and not made by boxd.
