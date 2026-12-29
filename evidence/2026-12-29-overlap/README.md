# Resume first and prepare memory in the background

## Shared queue · current experiment

[Hosted KVM job](https://github.com/LSUDOKO/nine-lives/actions/runs/52523739567/job/162499406966) · [Kill trace](queue/overlap-kill.json) · [Renewal trace](queue/overlap-renew.json) · [Protocol](../../benchmarks/README.md#resume-first-with-spare-cpu-slots)

Each row compares 20 randomized blocks on one guest, on kernel 7.0.0-1024-azure. A block contains demand paging, synchronous prefault and the new background policy. The guest has 4 active vCPUs, 4 spare hotplug slots and 256 MiB of base RAM. The timer includes the operator command through two verified 128 MiB sweeps. The following figures are medians in milliseconds.

| Action | Pause, demand | Pause, sync | Pause, background | Total, demand | Total, sync | Total, background |
|---|---:|---:|---:|---:|---:|---:|
| Kill | 10.42 | 58.38 | **10.81** | 352.04 | 214.50 | **210.64** |
| Renew | 11.33 | 59.46 | **10.79** | 392.37 | 264.70 | **217.34** |

Background prefault beat synchronous prefault on pause in all 40 blocks. It beat it on total time in 17 of 20 kill blocks and all 20 renewal blocks. Median paired total savings were 11.87 and 47.42 ms. Maximum total times fell from 348.64 to 274.43 ms for kills and from 346.23 to 233.70 ms for renewals. Every background sample recorded 256 MiB of KVM progress. The guest boot and sweep sequence stayed intact.

The renewal action here exercises the same binary. These figures describe a dense memory workload, not time to commit a database write. The runner differs from the earlier fixed-partition trial below. Compare policies within each run. Differences between hosts prevent attributing the change in worst-case time to the new queue alone. Demand paging remains the default.

The raw files are unchanged from revision 26baf09, artifact 18145677323, ZIP SHA-256 `8dfb89d5c431aa0187577b9890fc63face80713c242c690e28182d9339818a5c`. Recompute all four reports with `python3 -m unittest discover -s tests -p test_recorded_overlap.py`.

## Fixed partitions · initial experiment

[Hosted KVM job](https://github.com/LSUDOKO/nine-lives/actions/runs/52522423180/job/162494951817) · [Forced exits](overlap-kill.json) · [Planned handoffs](overlap-renew.json) · [Protocol](../../benchmarks/README.md#resume-first-with-spare-cpu-slots)

This is the **first implementation at 30dc3df**, with fixed address partitions. One Ubuntu runner with kernel 7.0.0-1021-aws ran two 4-vCPU guests with four additional offline slots. Each guest used 256 MiB of RAM. For each action the harness ran 20 randomized blocks with one trial per policy. Every recovery returned two checked 128 MiB sweeps. The planned handoffs reopened the same build.

| Action | Policy | Median pause | Median total | Maximum total |
|---|---|---:|---:|---:|
| Kill | Demand | 12.07 ms | 621.01 ms | 672.31 ms |
| Kill | Synchronous prefault | 39.44 ms | 265.21 ms | 278.80 ms |
| Kill | Background prefault | 11.68 ms | 236.15 ms | 365.04 ms |
| Renew | Demand | 10.30 ms | 668.54 ms | 676.74 ms |
| Renew | Synchronous prefault | 40.38 ms | 263.18 ms | 300.53 ms |
| Renew | Background prefault | 11.91 ms | 263.78 ms | 271.16 ms |

Background prefault shortened standstill in 40 of 40 comparisons against synchronous prefault. It improved total response time in 16 of 20 kill blocks and 9 of 20 renewal blocks. Median paired total savings were 28.48 ms and −1.19 ms, respectively. These samples do not establish a universal speedup.

**Slow cases.** At lives 4 and 59 of the kill run, the host observed only 202 and 192 MiB of KVM progress at inspection. The latter took 365 ms in total. A late update to the progress counter, scheduling or an unavailable worker could affect the result. The data cannot identify the cause. The subsequent patch shares a queue so a worker that cannot claim a slot leaves its unclaimed chunks available to peers.

Recompute with `python3 benchmarks/overlap.py --verify evidence/2026-12-29-overlap/overlap-kill.json` and repeat with `overlap-renew.json`. These are unchanged extracts from artifact 18143899977. The original ZIP matched SHA-256 `c892f1642359f53a524f77b7565c1de015702c631eec7ce1ea600818200c705c`.
