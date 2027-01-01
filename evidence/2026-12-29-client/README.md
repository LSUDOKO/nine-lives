# How long did a connected client wait?

A separate guest sent 5,951 timed requests over one TCP connection across 60 monitor handoffs. Every reply had the expected sequence, process token, guest boot ID and page count. The server checked one byte on every 4 KiB page of 128 MiB for each request.

[Hosted KVM run](https://github.com/LSUDOKO/nine-lives/actions/runs/52530284267/job/162521658655) · [Harness](../../benchmarks/roundtrip.py) · [Client and server](../../benchmarks/roundtrip_guest.py) · [Raw times](roundtrip.json)

| Event | Mapping policy | Median monitor pause (ms) | Median peak RTT (ms) | Worst RTT (ms) | Windows over 100 ms |
|---|---|---:|---:|---:|---:|
| Kill | Demand | 15.72 | 221.26 | 229.12 | 10/10 |
| Kill | Synchronous | 64.58 | 96.55 | 100.81 | 2/10 |
| Kill | Background | 15.67 | 88.79 | 94.42 | 0/10 |
| Replace | Demand | 15.81 | 227.57 | 271.94 | 10/10 |
| Replace | Synchronous | 64.31 | 95.93 | 106.78 | 3/10 |
| Replace | Background | 16.61 | 89.37 | 130.62 | 2/10 |

Each of ten blocks shuffled the two events and the three policies within each event. The client waited 10 ms after each reply. Each window began before the host action and ran through at least one second after the observer saw confirmation. Each pair in `samples` gives the request offset and round-trip time in nanoseconds. Take the slowest reply in each window, then the median across ten windows. This captures requests in flight and can include unrelated stalls. A pause between requests may be missed. A slow reply also reduces offered load.

Background mapping kept the median pause close to demand paging and shortened typical peak waits. The slowest background replacement took longer than the slowest synchronous one. These results come from one hosted machine, four running guest CPUs with four spare hotplug slots, a dense read workload and two builds of the same source differing by symbol stripping. The extra mapping policies are experimental.

## Separate storage stress trial

[Hosted KVM run](https://github.com/LSUDOKO/nine-lives/actions/runs/52530669488/job/162523518207) · [Progress](kills.jsonl) · [Final report](kills.json)

All 60 monitor and storage interruptions survived on the 512 MiB guest. Each replacement storage PID became the next target. All 25,417 blocks read back correctly. Median monitor pause was 16.064 ms and the median disk interval was 521.771 ms. The disk can take considerably longer than the monitor to recover. The earlier [timeout](https://github.com/LSUDOKO/nine-lives/actions/runs/52522483573/job/162495509819) left insufficient evidence to establish its cause.

Run from the checkout root to replay the traces and check the table, progress journal and PID chain.

```sh
python3 benchmarks/roundtrip.py --verify evidence/2026-12-29-client/roundtrip.json
python3 -m unittest discover -s tests -p test_recorded_client.py
```
