# Can a worker get ahead of the guest’s first memory scan?

I tried preparing the end of a scan first, expecting less overlap with a guest starting at the beginning. The first complete two-host comparison favored **following the guest’s order**. Neither direction kept every reply below 100 ms.

## What the client saw

Each host ran two Virtax 0.1.30 guests on KVM. The observer scheduled a request every 20 ms on one TCP connection, including during recovery. The server checked a random byte on each of 32,768 pages in 128 MiB for every request. Two CPU workers and a synchronous direct-I/O writer had to keep progressing. The verifier checks request sequence, boot, session, memory coverage, life changes and the installed executable.

Each host used the same seeded order of 60 windows. Each policy saw ten monitor kills and ten switches between stripped and unstripped builds. The table counts replies taking at least 100 ms from their scheduled arrival. Maxima include queuing. Monitor standstill uses a separate clock and measures only part of the interruption.

[Complete comparison](https://github.com/LSUDOKO/nine-lives/actions/runs/53133042127) at [6dc1e4b](https://github.com/LSUDOKO/nine-lives/tree/6dc1e4b)

| Host | Policy | Late / requests | Worst reply | Longest standstill |
|---|---|---:|---:|---:|
| 1 | Demand | 296/1,292 | 435.840 ms | 28.896 ms |
| 1 | Forward | 82/1,294 | 207.264 ms | 30.944 ms |
| 1 | Reverse | 98/1,289 | 208.944 ms | 26.399 ms |
| 2 | Demand | 253/1,379 | 372.241 ms | 81.820 ms |
| 2 | Forward | 50/1,349 | 155.390 ms | 28.016 ms |
| 2 | Reverse | 87/1,405 | 352.843 ms | 257.022 ms |

## How it works

The guest publishes a page list before injection. The harness checks it against a bitmap. Reverse mode changes the order of 512 KiB blocks and preserves order inside each block. After releasing guest CPUs, the [experimental monitor](../../benchmarks/sweep30.diff) uses one offline hotplug vCPU for KVM_PRE_FAULT_MEMORY. Only a test guest with 256 MiB of base RAM and a valid list of 32,768 distinct frame numbers qualifies. Ordinary releases do not apply this patch. A static page list can become stale if a workload moves its memory.

[The initial attempt](https://github.com/LSUDOKO/nine-lives/actions/runs/53132861353) failed verification on both runners. Forward windows 17 and 37 reported just 20,512,768 and 192,512 bytes of coverage respectively. Both traces are retained and excluded from timing comparisons. A worker could stop on a busy vCPU lock or interrupted ioctl. These traces do not identify which happened. The revised worker retries temporary contention and interrupted requests with no progress within the existing 500 ms budget.

## Repeat with bounded retries

[Fresh runners](https://github.com/LSUDOKO/nine-lives/actions/runs/53133678184) at [bc6b6cb](https://github.com/LSUDOKO/nine-lives/tree/bc6b6cb) completed all 120 handoffs. The verifier required zero preparation for demand paging and exactly 134,217,728 bytes per prepared window. All four prepared groups met that requirement.

| Host | Policy | Late / requests | Worst reply | Longest standstill |
|---|---|---:|---:|---:|
| 1 | Demand | 270/1,358 | 407.762 ms | 81.767 ms |
| 1 | Forward | 77/1,380 | 182.822 ms | 46.642 ms |
| 1 | Reverse | 92/1,411 | 195.387 ms | 31.098 ms |
| 2 | Demand | 299/1,408 | 432.452 ms | 56.658 ms |
| 2 | Forward | 14/1,390 | 143.325 ms | 51.467 ms |
| 2 | Reverse | 30/1,355 | 181.428 ms | 78.805 ms |

Forward reduced the miss rate from 20.57% to 3.29% against demand paging on these hosts. It had fewer misses than reverse on each host in both complete comparisons. Neither the hosts nor the scheduling noise are identical between runs, so the change between comparisons cannot be attributed to retries. The earlier TCP timer experiment used another release and mapping strategy.

Run `python3 evidence/2027-01-01-sweep/replay.py` from the repository root to verify the four complete reports and reproduce both rejections. Each run directory contains the original JSON compressed with gzip and GitHub's IDs and SHA-256 digests for the downloaded ZIP archives. For a live repeat, dispatch [working set direction](../../.github/workflows/sweep.yml) on disposable KVM runners.

The port also exposed an [obsolete processor shutdown patch](https://github.com/LSUDOKO/nine-lives/actions/runs/53132861199) and a [mismatched released monitor](https://github.com/LSUDOKO/nine-lives/actions/runs/53132861262). Both failed before measurement. [Fixed arrivals](https://github.com/LSUDOKO/nine-lives/actions/runs/53133678194) and [first touch](https://github.com/LSUDOKO/nine-lives/actions/runs/53133678468) passed after the fixes.
