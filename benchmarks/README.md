# First access after recovery

The client can wait longer than the VMM's standstill. Does touching a large guest working set cost more after a handoff? This benchmark measures one part of that question.

A guest writes a random byte on each of 32,768 pages in a 128 MiB allocation. It keeps the allocation for the whole run. After a warmup, each pair contains one monitor kill and one uninterrupted control in seeded random order. Both arms wait 100 ms after the host action before requesting two consecutive sweeps. The guest times each strided read with its monotonic clock and checks all sampled bytes outside the timed section.

The primary statistic is the median of the per-pair differences in first-sweep time (kill minus control). The second sweep is a warm comparison. The program rejects a broken sequence, changed boot, unexpected monitor transition or incorrect sample. No performance threshold determines pass or failure.

On a disposable worker with the matching patched VMM installed, configured vx and Python 3, run

```sh
. ~/virtax/env
sudo --preserve-env=VIRTAX_API,VIRTAX_API_KEY env "PATH=$PATH" python3 benchmarks/first_touch.py --pairs 20
```

The guest remains available for inspection. The command prints its removal command. The [workflow](../.github/workflows/pages-benchmark.yml) uses the released v0.3.0 monitor and stores `first-touch.json`, including the order, both times, life numbers and standstills.

The sweep timer excludes the monitor pause, guest exec startup, request delivery and integrity comparison. The two arms have different elapsed time since the previous sweep. Scheduling, cache state, page size and virtualization overhead can all affect the result. The experiment cannot attribute an observed difference to page tables alone or explain every millisecond of client latency.

## Does a smaller first sweep pay for a longer handoff?

The [recovery crossover](recovery.py) measures the entire wait from starting `ninelives kill` until the host has received and decoded the checked result of **two** guest memory sweeps. There is no deliberate delay between handoff and request. This includes CLI startup, keeper discovery, guest exec and the response. It excludes the subsequent inspection of the death record. It is neither bare monitor downtime nor a persistent client's TCP latency.

The [experimental patch](prefault.patch) is outside the release patch series. On x86-64 it checks for a host marker next to the machine's `.lives` file, with the extension replaced by `.prefault`. Only a replacement monitor with at most 512 MiB of base RAM opts in. Before the vCPUs start running, up to four threads issue [KVM_PRE_FAULT_MEMORY](https://docs.kernel.org/virt/kvm/api.html#kvm-pre-fault-memory) on separate vCPU descriptors over disjoint guest physical ranges. It requests read mappings, never writes guest memory, and leaves errors or incomplete ranges to ordinary page faults. Workers check a shared 500 ms deadline between 2 MiB requests. A blocking ioctl can exceed that deadline. The byte counter measures kernel-reported progress, not guaranteed future residency.

The [workflow](../.github/workflows/recovery.yml) builds this variant, runs monitor tests, then installs it on a disposable hosted KVM worker. It uses one 4-vCPU, 256 MiB VM holding the same 128 MiB workload throughout. Each of 20 pairs has two SIGKILL recoveries in seeded random order. The same binary handles both. Only one arm has the marker. Both wait 500 ms before the next injection. The primary result is the median within-pair difference in total time (demand minus prefault). Positive means prefault won. The two numbers per timing field are median and maximum, in milliseconds.

Inspect the raw `recovery.json` artifact on any machine with Python 3.

```sh
python3 benchmarks/recovery.py --verify recovery.json
```

A run with zero reported progress in a treatment arm fails verification, even when the guest survives. Partial progress is retained. Inspect `prefault_bytes` per event. Repeated pairs share a host and guest. Do not extrapolate to large or sparse guests, dedicated hardware, live application traffic or write-heavy workloads. Preparing rarely used pages may waste CPU and memory and delay every other guest request.

### Trying the policy on a disposable worker

Use a separate worktree so the experimental patch never enters your normal build. Follow the [build prerequisites](../tools/build), then run from the repository root on a configured x86-64 virtax 0.1.25 test host.

```sh
git worktree add --detach ../nine-lives-prefault HEAD
cd ../nine-lives-prefault
cp benchmarks/prefault.patch patches/0011-prefault.patch
tools/build test
sudo ./ninelives install out/virtax-vmm
```

Create a new small test guest under that monitor. Use its full ID in place of `mch_example`. Choose an application that immediately reads most of memory. Avoid this experiment for pause-sensitive services. The selector sends no signals.

```sh
sudo python3 benchmarks/prefault.py mch_example on
sudo ./ninelives renew mch_example
sudo python3 benchmarks/prefault.py mch_example status
sudo python3 benchmarks/prefault.py mch_example off
```

The marker requests prefault on subsequent handoffs including unexpected deaths. Check `current_prefault_bytes` after a handoff for actual coverage. Zero means no progress, for example on an unsupported kernel or oversized guest. Disable the marker before removing the guest. This host-side state lives in the volatile VMM runtime directory. Changing the marker does not alter the mappings of a running VM. Restore the prior compatible binary after the test and retire the test guest. The regular release has no prefault support.

## Resume first with spare CPU slots

For a VM with spare CPU hotplug slots, the experimental [overlap patch](overlap.patch) moves mapping work off the handoff path. The keeper and journal complete the existing ownership checks. The monitor opens the guest run gate before starting any mapping work. Up to four workers issue KVM read-prefault requests on offline vCPU descriptors. They never run guest instructions. Guest vCPUs can fault in their own pages at any time.

These slots are virtual CPU capacity reserved when creating the VM. They do not guarantee free physical cores. The workers compete for CPU time, cache and memory bandwidth. A shared queue hands each available worker up to 2 MiB at a time. See the [first trial and its slow cases](../evidence/2026-12-29-overlap) for why the design changed. They only try to acquire an idle slot, recheck the guest's online CPU set before each 2 MiB request and stop on contention, an error or the shared 500 ms deadline between requests. An in-progress ioctl can delay hotplug or teardown. The monitor joins the workers before disposing of its processors. With no spare slots the guest uses ordinary demand paging. The experiment covers small x86 guests with at most 512 MiB of base RAM. It does not cover simultaneous resizing or production fleet load.

### Experiment

The [hosted workflow](../.github/workflows/overlap.yml) applies `prefault.patch` and then `overlap.patch` in a disposable checkout. Neither is in the release series. For a manual build follow the separate worktree procedure above and copy `benchmarks/overlap.patch` to `patches/0012-overlap.patch` before running `tools/build test`.

Create a fresh small VM under that binary with `--cpus 4 --most-cpus 8 --memory 256M`. Supply the full VM ID. The selector changes a policy marker, never signals the VM, and refuses to overwrite a different experiment's marker.

```sh
sudo python3 benchmarks/prefault.py mch_example overlap
sudo ./ninelives renew mch_example
sudo python3 benchmarks/prefault.py mch_example status
sudo python3 benchmarks/prefault.py mch_example off
```

The progress counter is asynchronous. A reading of zero can mean the workers have not reported yet, no spare slot is available, or the kernel did not perform the work. Turning the policy off affects future handoffs. Disable it before removing the test VM.

### Measurements

[The harness](overlap.py) runs a separate guest per action. Each of 20 randomized blocks contains demand paging, synchronous prefault and background prefault with the same binary and guest shape. A kill sends SIGKILL. A renewal reopens the same installed build through the planned replacement path. The [two-VM ledger trial](../docs/transactions.md) covers changing executables. Each guest holds a 128 MiB working set.

Standstill ends at the existing ownership transfer boundary. Total time includes the CLI command through a verified reply containing two page sweeps. It does not wait for background work to finish. The monitor may perform work after a reply. The harness records progress when it inspects the life, rejects zero progress in either treatment and retains partial coverage. Each timing array gives median and maximum in milliseconds. The paired savings fields use the unit in the key. Positive means overlap was faster than synchronous prefault. Always compare both pause and total response time. This test cannot establish fleet-wide throughput or typical database latency.

### Measure queued requests across a handoff

The **fixed arrivals** workflow runs the loaded two-guest experiment with
`python3 benchmarks/roundtrip.py --live --heavy --fixed-rate` on disposable
KVM. The observer schedules one request every 20 ms within each window
even when earlier replies have yet to arrive. It drains outstanding replies
before moving to the next window. Connection loss, an invalid sequence or
identity, or a full 256-request backlog fails the trial. Earlier complete
windows stay in the artifact. A partial run cannot pass replay.

Replay with `python3 benchmarks/roundtrip.py --verify roundtrip.json`.
For sample i starting at zero, the recorded pair is send offset and time
to read the reply in nanoseconds. Subtract i times period_ns from their
sum for the planned-arrival latency. This includes observer scheduling
delay. The summary reports maximum dispatch lag, peak outstanding requests,
and the count of replies taking at least 100 ms. The older window count
uses strictly greater than 100 ms. The original sequential mode measures
time from send and still waits 10 ms after each reply.

These clients run in separate guests on one host. A paused observer can
dispatch overdue requests in a burst. TCP ordering can delay later replies.
Neither observation isolates monitor pause or represents a fleet percentile.

### Separate queued replies from guest scan time

The service delay workflow uses two independent disposable Virtax 0.1.26 runners.
Each maintains a single connection under the same two hash workers, synced
disk load, 128 MiB scan and two KVM prefetch workers. Before each window the
client requests the original settings, TCP_NODELAY on the server, or TCP_NODELAY
plus guest thread affinity. The last mode reserves guest CPU 0 for the service
among these four threads. It cannot reserve the underlying host core.

Run `python3 benchmarks/service_delay.py roundtrip.json` on the downloaded trace.
Each service row holds elapsed scan time, thread CPU time and the server TCP
retransmission counter sampled before sending the reply. The first two are
durations in guest nanoseconds. Counter deltas exclude retransmissions after
the final sample. A guest clock may pause during recovery. Never subtract
the monitor pause from the scan time or add them to estimate a request delay.

The client measures scheduled delay including dispatch lag. Match the slowest
sequence to its own service sample. A quick scan can still follow a long queue.
The TCP_NODELAY setting targets delayed small writes on a stream with
unacknowledged data ([tcp(7)](https://man7.org/linux/man-pages/man7/tcp.7.html)).
[Affinity](https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html)
tests whether competing guest threads contribute. Both are opt-in lab settings.

### Test page preparation in reverse scan order

The scan order workflow (`--live --heavy --fixed-rate --traversal`) keeps
TCP_NODELAY enabled at both ends. Compare two KVM prefetch workers alone
(`duo`) with host preparation plus KVM in guest scan order (`forward`)
or the opposite priority (`reverse`). Both staged policies visit the
same physical spans. Reversing the priority helps test whether workers
compete with the advancing guest. It does not reverse the service's reads
or change the bytes checked. The VMM still coalesces nearby frames.
The order digests record which lists the harness wrote. They cannot
attest to actual execution order across concurrent workers.
