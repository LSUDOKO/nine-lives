# Nine Lives for Virtax

**Keep the same running Linux machine when its virtual machine monitor dies, freezes or needs an upgrade.** A replacement monitor takes over the existing KVM machine on the same host. The guest application needs no checkpoint API. A database can keep an open transaction and a remote client can keep its TCP socket.

[Design](docs/design.md) · [Run the proofs](REFERENCE.md#run-the-proofs-yourself) · [Failures and fixes](REFERENCE.md#runs-that-failed-and-what-they-mended) · [Operator guide and full results](REFERENCE.md)

## What makes recovery hard

Imagine a guest writes to a device and the monitor disappears **after changing the device but before marking the CPU exit complete**. Replaying the instruction could issue the write twice. Skipping it could silently lose a write. Even a read can change a device by consuming a ticket.

1. **Keep the machine alive.** A small keeper shares the monitor's address space and descriptors through Linux `CLONE_VM` and `CLONE_FILES`. It retains the KVM VM, guest RAM and vCPU descriptors. An optional [kernel module](kernel/ninelives.c) covers simultaneous keeper and monitor loss.
2. **Resolve the interrupted operation.** Each CPU numbers its exits. A device publishes its next journal page together with the exits it reflects. A successor can distinguish a pending request from an applied one and recover a side-effecting read's answer. A write that repeatedly crashes recovery can be [refused and reported](REFERENCE.md#when-the-monitor-crashes).
3. **Prevent two owners.** Virtax reconstructs device state through its own prepare and restore paths. An atomic ownership transition separates a candidate from the new owner. A late candidate cannot simply take the machine after its offer is revoked.
4. **Detect a live but stuck owner.** The [opt-in watchdog](WATCHDOG.md) samples a separate pulse and outstanding CPU exits and journal writes. A healthy timer cannot hide a stuck handler. The keeper sends SIGKILL through a process descriptor and still waits for death before recovery.

The [patch series](patches) applies to [Virtax 0.1.30](tools/release). The watchdog is source-only. Released binaries predate it.

## What an outside client observed

**[100 of 100 stopped monitors recovered](evidence/2027-01-02-watchdog)** on a disposable KVM runner. A second VM issued 12,419 questions over one TCP connection without a lost, repeated or out-of-order answer. The guest retained its boot ID and validated 23,051 direct disk reads without a mismatch.

| From [the KVM run](https://github.com/LSUDOKO/nine-lives/actions/runs/53296146085) | Median | Worst |
| --- | ---: | ---: |
| SIGSTOP to observed death | 1.48 s | 1.59 s |
| Death to replacement ownership | 18.14 ms | 29.94 ms |
| Client request overlapping a freeze | 1.52 s | 3.17 s |

With detection disabled, a connected client timed out after three seconds. With it enabled, the control completed 11,913 synced writes in 30 seconds. There were no false kills during that run, a four-second storage stop, a five-second monitor stop while paused, capture, hibernation or wake.

**26 of 26 hang locations recovered.** In a separate instrumented build, 13 stops recovered in under 1.7 seconds. The other 13 used the existing 15-second candidate deadline. Two additional single-worker stalls recovered while the heartbeat continued. Four guest CPUs checked 301,026 writes and as many reads with no discrepancy. [Inspect every attempt](evidence/2027-01-02-watchdog/points.json).

### PostgreSQL when the primary fails

A third VM ran **16 PostgreSQL clients**. Each received 32 payment confirmations, then paused inside a new transfer after both accounts had changed. The test killed the Virtax monitor and keeper together and confirmed both exits before proceeding.

| [KVM experiment](https://github.com/LSUDOKO/nine-lives/actions/runs/53299276149) | Acknowledged payments retained | Outcome for 16 open transfers |
| --- | ---: | --- |
| Kernel retained the VM | 512/512 | All 16 committed on their original connections |
| Primary VM lost, synchronous standby promoted | 512/512 | All 16 rolled back. Clients need new connections. |

Both runs reconciled one additional commit with a withheld reply, rejected a conflicting retry and passed PostgreSQL integrity checks after restart. [Inspect the receipts, wallet balances and timing](evidence/2027-01-02-postgres).

**Three successive worker losses under writes.** Across [ten independent KVM trials](evidence/2027-01-02-encoding), each VM kept 16 open transactions and 16 continuous writers connected through three worker removals. All 480 interrupted transfers committed. All 394,680 write receipts matched after PostgreSQL restarted on its dedicated Virtax disk. The slowest round took 4.10 seconds. Within each trial the kernel, control plane and storage pool survived.

**When bandwidth is scarce.** At a 1 Gbit/s ingress limit, optional LZ4 compression reduced bytes per write by 82.1% and increased write throughput by 57.3%. On unrestricted local links throughput fell 20.5%. The [worker patch](experiments/pg_chain/standby-lz4.patch) leaves compression off by default. [Measurements, costs and failed attempts](evidence/2027-01-02-encoding).

**Separate KVM installations.** In a [two-runner test](https://github.com/LSUDOKO/nine-lives/actions/runs/53299440734), the source Virtax services died with 16 transactions open. The surviving payment service retained 64 acknowledged payments, resolved 16 uncertain outcomes and accepted 48 more. All 128 matched after restart. This protocol mirrors payments between databases. It requires a surviving controller to verify the old writer is gone and does not transfer SQL connections.

### Earlier results

| Earlier experiment | Observation | Evidence |
| --- | --- | --- |
| Stock Virtax compared with Nine Lives | Stock lost the guest on its first kill. Nine Lives survived 1,000 of 1,000 SIGKILLs with a 16.7 ms median monitor standstill. | [Results and distributions](REFERENCE.md#results) |
| Transaction in progress | A second VM checked five commits, one rollback and four retry scenarios. The final balance moved by 901 cents. Duplicate and conflicting requests could not charge twice. | [Author report](docs/author-report.md) · [Raw ledger](evidence/2027-01-01-retry/transactions.json) |
| Crash between device operations | A four-CPU guest checks counters and read tickets across 26 named fault locations. | [Injection harness](prove/points) · [Results](REFERENCE.md#death-at-each-of-26-places) |
| Bare metal | 15,915 of 15,915 deaths survived in the recorded series. | [Hardware and workloads](docs/real-server.md) |

**Timing matters.** Monitor standstill measures the handover. Client delay can include detection, disk reattachment and TCP retransmission. [Heavy workloads still miss a 100 ms client deadline](docs/experiments.md). A successful run does not bound future tail latency.

## Try it

From a checkout, run `./try --offline` to verify the archived evidence and `python3 -m unittest discover -s tests` to run the local tests.

On a **disposable Ubuntu 26.04 x86-64 KVM host** with passwordless sudo, `./try` sets up Virtax, SSH and networking, replaces the monitor, and tests a SQLite writer. To reproduce the freeze tests use the [source build and workflow](.github/workflows/prove.yml). See [installation and rollback](REFERENCE.md#use-it) before making changes to a server.

## Scope and limits

A host failure ends a single-host machine. The watchdog is off by default. It cannot detect every deadlock, and long scheduling stalls can resemble a hang. Paused machines are exempt. Recovery does not preserve open vsock sessions such as `vx machine exec`. Nine consecutive lives shorter than 250 ms end recovery. [Full limits](REFERENCE.md#limits)

**Separate two-server experiment.** A standby receives changed pages and disk log positions before output is released. In the AWS series, 17 of 17 turns preserved 127,677 ordered answers, including 11 primary-server failures. A separate permanent termination left the client waiting 4.0 seconds. The protected guest used one CPU and 256 MiB. A request took about 41 ms instead of 1 ms, and protection must be rebuilt after failover. [Protocol, failures and costs](docs/lost-server.md) · [Raw records](evidence/2027-01-02-lost-server)

[Prior work](REFERENCE.md#prior-work) · [Upstream Virtax reports](REFERENCE.md#faults-found-in-virtax) · [Licence](REFERENCE.md#licence)
