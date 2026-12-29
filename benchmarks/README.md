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
