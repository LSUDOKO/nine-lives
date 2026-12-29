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
