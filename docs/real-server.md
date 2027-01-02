# On a real server

CI runs the proofs on GitHub's runners, where KVM itself runs in a virtual machine and the server is shared. So on 1 January 2027 I rented one whole server and ran them there, with the monitor that v0.4.0 releases.

| | |
| --- | --- |
| Server | AWS `m5zn.metal`, one customer, `systemd-detect-virt` says `none` |
| Processors | Two Intel Xeon Platinum 8252C at 3.8 GHz, 48 threads |
| Memory | 188 GiB |
| Disk | A network volume of 400 GB (gp3), 125 MiB/s. For the last proofs, from `prove/points` on, 1,000 MiB/s |
| System | Ubuntu 26.04, Linux 7.0.0-1021-aws, virtax 0.1.30 |
| Monitor | SHA-256 `a9af9041…c2f1713`, from [run 53139622918](https://github.com/LSUDOKO/nine-lives/actions/runs/53139622918) |

**15,915 deaths, and every machine went on from each.** No answer was lost, repeated or out of order, no disk block was wrong, and no machine started again.

## A full server

[`prove/many`](../prove/many) fills the server with 200 machines, and then with 500, more than ten for each processor thread. One more asks all of them, over one TCP connection each that stays open from the first round to the last.

| What is killed at once | Rounds | Machines that went on | Half of them within | The last one after |
| --- | ---: | ---: | ---: | ---: |
| The monitor of each of 200 machines | 10 | **2,000 of 2,000** | 135.7 ms | 234.1 ms |
| Every process of virtax, 201 machines on it ¹ | 5 | **1,005 of 1,005** | 223.9 ms | 344.9 ms |
| The monitor of each of 500 machines | 5 | **2,500 of 2,500** | 438.5 ms | 742.1 ms |
| Every process of virtax, 501 machines on it ¹ | 3 | **1,503 of 1,503** | 696.9 ms | 1,175.7 ms |

<p align="center"><img src="media/chart-real.png" alt="A dot for each of 200 machines in each of ten rounds, and of 201 machines in each of five: when it ran again after the first kill. All of them by 234 ms, and by 345 ms when all of virtax was killed." width="100%"></p>

The times are from the first kill of the round, so they include the killing of all the others: up to 35 ms for 200 monitors, and 122 ms for all of virtax. Meanwhile 121,918 and 195,053 answers came, in order. The picture shows the rounds of 200. virtax itself was back after 10 to 16 s, and the machines did not wait for it.

[The same, recorded in a terminal](../evidence/2027-01-01-real-server/casts/many.cast), with three rounds, and [the same with 500 machines and all of virtax](../evidence/2027-01-01-real-server/casts/many-500.cast).

## One machine, killed again and again

Each row is one machine that lived through all of its deaths, and another that asked it over one TCP connection.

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

Together they answered 1,125,731 questions, and 669,617 disk blocks were written, read back and compared.

## Every other proof

| Proof | What it did here | Result |
| --- | --- | --- |
| [`prove/everything`](../prove/everything) | Killed every process of virtax under two machines, 10 times | Both went on each time, after 35.0 to 52.5 ms |
| [`prove/points`](../prove/points) | Had the monitor die at each of 26 named places between two stores | 237 deaths, 2 to 28 at each, nothing made twice or lost |
| [`prove/shapes`](../prove/shapes) | Killed the monitor in 15 harder moments: paused, resized, hibernated, restarted | 15 of 15 |
| [`prove/stream`](../prove/stream) | Typed to a command in the machine through 50 deaths | Each of 21,495 lines answered once and in order |
| [`prove/renew`](../prove/renew) | Put a new build under six machines at work, then a broken one | All went on, after 22.8 to 39.2 ms; the broken build was given up at the first |
| [`prove/transactions`](../prove/transactions) | Cut off transfers of money at each of their steps | None lost, none made twice |
| [`prove/shrink`](../prove/shrink) | Gave a machine processors and took them back, 60 times | It never fell silent |

### The two runs that failed first

`prove/renew` failed here at first. It puts the new build under one machine after the other, and has each make a synced write before it goes on to the next. On the fifth machine that write took 18.4 s. The limit is 10 s, so `ninelives renew` stopped there and left the sixth machine alone, as it is to do. The machine itself had stood still for 13.4 ms.

The cause was the server's disk. It was a network volume with a limit of 125 MiB/s, the working machines write as fast as they can, and by AWS's own count it stood at that limit for most of the 45 minutes before. A write in the same machine had taken 9.7 s before the new build came near it. With the volume's limits raised, to 1,000 MiB/s and 8,000 operations a second, and nothing else changed, the proof passed twice. Since then it allows 60 s, as it is not there to measure a disk. [What the first run said](../evidence/2027-01-01-real-server/console/renew-slow-disk.txt).

`prove/many` with 500 machines and all of virtax killed also failed at first. Every machine went on in all three rounds, but the proof could not read the answers that one of them had written down, so it proved nothing about them, and its deaths are not counted here. virtax's storage pool was full: it had the 64 GiB of virtax's own example, and virtax wrote 378,044 times that it held back its last 256 segments. With a pool of 256 GiB the proof passed. [What the first run said](../evidence/2027-01-01-real-server/console/many-500-everything-full-pool.txt).

## Where the time goes, and how to have less of it

A machine stands still some milliseconds longer than on GitHub's runners. I had expected the opposite, so I looked for the reason.

| Medians of 300 kills of the monitor | Here | GitHub, v0.3.0 |
| --- | ---: | ---: |
| The keeper wakes and reads the machine from KVM | 15.8 ms | 4.1 ms |
| What served the machine is stopped | 0.3 ms | 0.5 ms |
| The new process starts | 3.6 ms | 2.9 ms |
| `prepare`, virtax's own | 2.7 ms | 2.3 ms |
| `restore`, virtax's own | 1.4 ms | 3.6 ms |

All of the difference is in the first step, and it is not the keeper's own. [A trace of 40 kills](../evidence/2027-01-01-real-server/wait) shows what it waits for. The monitor's processor threads are gone 0.12 ms after the signal. Its two network threads, which are the kernel's own (`vhost`), end 16 ms after it, last in all 40, and only then does the kernel give out that the process is dead. They move packets in and out of the machine's memory, so the keeper does not take the machine before.

What they do in that time is one line of Linux: `vhost_worker_killed()` calls `synchronize_rcu()`, which took 16.6 ms at the median of 40 calls, 6.7 to 25.9. Linux has a faster way for that, and a switch for it:

```sh
echo 1 | sudo tee /sys/kernel/rcu_expedited
```

| Off and on in turns, 150 kills of the monitor each time | Standstill: half within | Client's wait: half within |
| --- | ---: | ---: |
| `0`, as Linux has it | 23.7 and 24.2 ms | 25.9 and 27.2 ms |
| `1` | **8.6 and 8.5 ms** | **10.9 and 11.1 ms** |

| | `0` | `1` |
| --- | ---: | ---: |
| The monitor of each of 200 machines at once: half went on within | 135.7 ms | 122.8 ms |
| The last of them | 234.1 ms | 240.5 ms |
| The monitor of each of 500 machines at once: half went on within | 438.5 ms | 407.3 ms |
| The last of them | 742.1 ms | 788.6 ms |
| Monitor and keeper in one step, by the kernel: half within | 22.4 ms | 9.0 ms |

All 3,400 deaths of these runs were survived too. The setting takes away most of the standstill of a single machine. When hundreds die at once it changes little, and the last one is back no sooner. Every other number on this page is with the switch off. Nine Lives does not set it: it holds for the whole server, and makes the kernel interrupt processors for what it otherwise waits for. I have not measured what that costs a busy one.

## What it costs here

Four machines of either kind in turns, that nobody killed, against virtax's own monitor:

| | Difference |
| --- | ---: |
| Disk reads per second | +2.0% |
| Synced disk writes per second | +34.3% |
| Network round trips per second | −1.3% |
| Compute | −3.6% |
| Time until ready (less is better) | +6.5% |
| Memory for each monitor | +233 KiB |

One run is too few to tell some percent from noise, and the writes went to a volume at its limit, so their 34% say nothing either. [Nine more runs](../REFERENCE.md#what-it-costs).

## Do it yourself

On an empty Ubuntu 26.04 server with no hypervisor under it, and `virtax-vmm` of the release in `out/`:

```sh
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
mkdir -p out && curl -fsSL https://github.com/LSUDOKO/nine-lives/releases/download/v0.4.0/virtax-vmm -o out/virtax-vmm && chmod +x out/virtax-vmm
prove/real-server ~/said
```

[`prove/real-server`](../prove/real-server) installs virtax, loads the module, runs the proofs one after the other and writes down what each said. They took 95 minutes here. `prove/points` is skipped unless [`tools/build`](../tools/build) has made its build, which can be told to die at a place. The 500 machines are two more commands, and want a storage pool of 256 GiB in virtax's `cluster.toml`:

```sh
prove/many --machines 500 --rounds 5
prove/many --machines 500 --rounds 3 --all-of-virtax
```

Every record, the console output and the recordings are in [`evidence/2027-01-01-real-server`](../evidence/2027-01-01-real-server).

Before it I rehearsed on a small server with a hypervisor under it. That found faults in the proofs, not in the monitor: a clock that was sampled for too short a time, and two proofs that ran on virtax's own monitor, as the one before them had put it back.
