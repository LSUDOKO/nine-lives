# A shorter wait for a memory-heavy guest, at the cost of a longer pause

The [experiment](../../benchmarks/README.md#does-a-smaller-first-sweep-pay-for-a-longer-handoff) compares ordinary demand paging with preparing KVM mappings on four vCPUs before resuming the guest. Both arms used the same experimental binary on each host. Both killed the monitor. Each of 80 recoveries returned two checked sweeps of 128 MiB, one byte per 4 KiB page, on the same boot within each run.

| Hosted KVM kernel | Median total, demand → prefault | Difference between medians | Median paired saving | Faster pairs |
|---|---:|---:|---:|---:|
| [7.0.0-1024-azure](azure.json) | 410.74 → 210.93 ms | 48.6% less | 198.18 ms | 20/20 |
| [7.0.0-1021-aws](aws.json) | 615.83 → 259.99 ms | 57.8% less | 355.58 ms | 20/20 |

The host timer starts before launching the kill command and ends when both sweeps have been checked and the host has decoded the response. It includes CLI and guest exec overhead. Each treatment reported 256 MiB of KVM progress and each control reported zero. The treatment targets the whole base RAM of this small guest. The jobs did not measure CPU consumption, sustained throughput, dedicated hardware or time to serve a real client.

| Kernel suffix | Median standstill, demand → prefault | Median first sweep, demand → prefault | Maximum total, demand → prefault |
|---|---:|---:|---:|
| azure | 9.04 → 64.53 ms | 270.41 → 40.71 ms | 451.80 → 307.17 ms |
| aws | 10.52 → 38.17 ms | 441.34 → 70.32 ms | 621.06 → 286.84 ms |

**For a service with a 25 ms pause budget, leave this off.** Both runs would miss that budget at the median with prefault enabled. A service touching little memory could pay the larger pause with little benefit. Repeated pairs on one VM share scheduling and memory state. Neither row estimates fleet-wide tail latency.

## Audit without KVM

From the repository root run

```sh
python3 benchmarks/recovery.py --verify evidence/2026-12-29-prefault/azure.json
python3 benchmarks/recovery.py --verify evidence/2026-12-29-prefault/aws.json
```

The JSON files are unchanged extracts. The SHA-256 values below apply to the downloaded ZIP files.

- [Azure kernel job](https://github.com/LSUDOKO/nine-lives/actions/runs/52518449056/job/162481497445), revision 365ec1c, artifact 18143667877, `093ea85b23e71f8cb8db500f2f16c89c620ebccd3086cfb6f167e601ef87a938`. The subsequent offline verifier also passed on this earlier artifact.
- [AWS kernel job](https://github.com/LSUDOKO/nine-lives/actions/runs/52518751612/job/162482506020), revision 7c228ab, artifact 18144780279, `eb7807d7030639e701d05d6d5ffebae274d017835ce7eb506e38bbbe9675d015`.
