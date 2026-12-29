# Can we get the guest running sooner?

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
