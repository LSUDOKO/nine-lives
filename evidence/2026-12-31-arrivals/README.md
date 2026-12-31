# Queued requests on one TCP session

[Fixed arrivals on disposable KVM](https://github.com/LSUDOKO/nine-lives/actions/runs/52867472484) at cd4ce25 on the supported release. Replay from the root with `python3 benchmarks/roundtrip.py --verify evidence/2026-12-31-arrivals/roundtrip.json`. The [benchmark notes](../../benchmarks/README.md#measure-queued-requests-across-a-handoff) describe how to reconstruct the planned arrival of every request.

The observer verified 4,350 replies over 30 kills and 30 renewals. The workload advanced by 31,435 synced write/read cycles. The largest monitor pause was 104.956 ms. All policies missed the strict 100 ms request deadline. Each row covers ten handoffs.

| Policy | Event | Max scheduled delay, ms | Max dispatch lag, ms | Peak outstanding | Requests ≥100 ms |
|---|---|---:|---:|---:|---:|
| Demand | Kill | 337.00 | 6.64 | 17 | 122/683 |
| Demand | Renew | 392.44 | 14.96 | 20 | 131/815 |
| Balanced | Kill | 118.42 | 10.47 | 6 | 18/651 |
| Balanced | Renew | 139.81 | 8.27 | 7 | 24/802 |
| Overlap | Kill | 129.40 | 6.38 | 7 | 17/652 |
| Overlap | Renew | 157.20 | 15.60 | 8 | 25/747 |

Balanced and overlap recorded 42 misses each. Balanced had the lowest maximum over both actions in this sample. The results cover a single host. The [sequential control](https://github.com/LSUDOKO/nine-lives/actions/runs/52867472451) uses different request timing and workload, so comparing its maxima cannot isolate a performance change. No default changed.
