# Recovery while the guest is busy

One client guest keeps one TCP connection open to a four-vCPU, 256 MiB server guest. For every request, the server checks one byte per 4 KiB page across 128 MiB. Two threads each hash a 1 MiB buffer repeatedly. A third writes random 256 KiB blocks through O_DIRECT, calls fdatasync, clears the buffer, and compares a direct read with every original byte. The disk working set wraps at 48 MiB. A failed worker terminates the server.

The host checks all three progress counters before the first event and after every window. Progress proves work completed between samples. It cannot prove uninterrupted service within a window. Guest-side progress snapshots run outside the recorded request window. Each event covers the host operation and at least a second after the observer sees confirmation. A planned replacement alternates stripped and unstripped binaries built from one source.

Ten seeded blocks each cover a kill and a replacement with each mapping policy in randomized order. The two new counters of interest are the highest client round-trip time across each group of ten windows and how many windows exceed 100 ms. A single slow window counts even if it coincides with unrelated host scheduling. The client waits 10 ms between requests and can miss a shorter interruption. These measurements cannot estimate a fleet-wide p99.

## Reproduce

Run the **loaded client** workflow on a disposable Ubuntu runner with KVM. It applies the prefault, overlap and balanced patches to the laboratory build. Neither the supported binary nor the guest CPU count changes. The cap is two offline vCPUs for balanced and four for overlap. A busy slot can reduce the number available. Both share the same 2 MiB work queue and 500 ms deadline. Demand paging has no workers.

## One hosted KVM trial

[Run 52591401463](https://github.com/LSUDOKO/nine-lives/actions/runs/52591401463/job/162733607200) · [Source](https://github.com/LSUDOKO/nine-lives/tree/2d23ab795e846bd397c6efd8ae7640a3a7aeacf6) · [Raw times](roundtrip.json)

All 5,792 timed requests completed on one connection. Between the first and last snapshots the server completed 21,380 synced block write and read pairs. The CPU threads hashed 70,729 and 70,940 MiB. These counts include the intervals between windows. Each background run reported 256 MiB mapped.

| Event | Workers | Median pause (ms) | Worst pause (ms) | Median peak RTT (ms) | Worst RTT (ms) |
|---|---:|---:|---:|---:|---:|
| Kill | Demand | 17.76 | 20.51 | 378.54 | 401.22 |
| Kill | 4 | 18.84 | 23.05 | 152.47 | 185.02 |
| Kill | 2 | 18.12 | 28.49 | 160.15 | 182.61 |
| Replace | Demand | 20.93 | 25.27 | 384.49 | 432.65 |
| Replace | 4 | 20.56 | 26.57 | 173.05 | 249.21 |
| Replace | 2 | 20.52 | 29.58 | 176.87 | 211.19 |

Two workers reduced the worst observed replacement RTT by 15.3% against four workers. Four workers had better median peaks and lower worst monitor pauses. Every window exceeded 100 ms on at least one request. This evidence supports offering the cap in the lab and keeping deployment defaults unchanged. Repeat on independent hosts before choosing a policy.

Replay from the repository root with these commands.

```sh
python3 benchmarks/roundtrip.py --verify evidence/2026-12-29-load/roundtrip.json
python3 -m unittest discover -s tests -p test_loaded.py
```
