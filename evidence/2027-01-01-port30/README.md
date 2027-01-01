# Virtax 0.1.30 recovery report

The port starts with [Virtax v0.1.30](https://github.com/boxd-sh/virtax/tree/ffa62d95155b3dc170f036f0379750c07e4de904). In this version, saving a CPU also has to account for a hypervisor running inside the guest. The keeper reads the state without tracing through a possibly abandoned lock, refuses an unsafe SMM save and preserves the upstream hypervisor flags. The guest still receives the upstream notification before its processors run. The failure tests below exercise normal Linux guests. They do not establish nested VM recovery.

## What failed first

The [first build](https://github.com/LSUDOKO/nine-lives/actions/runs/53107754116) exposed two missing fields in the saved state. After fixing them, [the next run](https://github.com/LSUDOKO/nine-lives/actions/runs/53108105496) failed during log collection. The runner could not enumerate the restricted monitor directory. Its shell passed a literal wildcard to tail. The fix runs find with the necessary privileges and keeps the private directory out of the artifact. The original run remains red. Its JSON is in [old30](old30).

In that run, six positive workloads survived 560 of 560 scheduled events. These include keeper-only events in the mixed workload. The stock monitor and the single-keeper build that lost both processes stopped as expected. The table gives the maximum observed time in each workload in milliseconds.

| Workload | Events | Standstill | Client wait in recovery windows |
|---|---:|---:|---:|
| Monitor | 100 | 124.217 | 134.05 |
| Monitor, 4 GiB | 100 | 71.575 | 81.16 |
| Mixed | 100 | 39.984 | 60.73 |
| Young replacement | 100 | 129.042 | 156.52 |
| Crash signal | 100 | 56.348 | 66.48 |
| Storage and monitor | 60 | 26.197 | 102.51 |

The targeted proof reached 237 of 240 attempted injections, covering all 26 sites. Three attempts at `heir.makes-a-write` missed. They are excluded from the death count. The transaction record also reconciles to 901 cents across nine receipts.

## Reproduce

From the repository root run `python3 evidence/2027-01-01-port30/replay.py`. This checks the events, elapsed times, storage process changes, stopped controls, site totals and payment ledger and requires the reported checks for stream, renewal and upgrade to pass. Each artifacts.tsv records the IDs and hashes of the downloaded ZIPs. Only the compressed JSON is committed.

For live testing, use the [port workflow](https://github.com/LSUDOKO/nine-lives/blob/68be7f7/.github/workflows/port30.yml) on disposable runners. These runs are of the port as it was then. Since 1 January 2027 the release series in `patches/` is this port, as eleven commits. To build locally on a disposable Linux checkout with the [build prerequisites](../../tools/build), run `ports/0.1.30/build`. It writes to `.build/port30/out`. Use a matching Virtax installation. To try the second keeper in a separate disposable checkout, append `benchmarks/dual.diff` once to `ports/0.1.30/monitor.diff` before building. Do not apply it over a separate kernel-rescue patch.

## Do earlier TCP retries help the application?

[Separate experiment on Virtax 0.1.26](https://github.com/LSUDOKO/nine-lives/actions/runs/53109126910), [source](https://github.com/LSUDOKO/nine-lives/tree/0aacc09). Two runners each did ten kills and ten replacements per policy. Each guest connection used TCP_NODELAY. We changed the Linux retransmission timeout floor and delayed acknowledgement cap on both endpoints and checked the values read back. No host-wide settings changed. Every request still checked all 32,768 pages, with two CPU workers and a synchronous disk write/read loop. Each request was due 20 ms after the previous one, even when earlier replies were outstanding.

| RTO floor / ACK cap | Runner 1 late | Runner 2 late | Worst scheduled delay | Client retransmissions |
|---|---:|---:|---:|---:|
| Original 200 / 200 ms | 38/1,387 | 46/1,277 | 171.31 ms | 45 |
| 40 / 8 ms | 34/1,384 | 44/1,281 | 181.71 ms | 34 |
| 20 / 8 ms | 31/1,350 | 36/1,277 | 162.85 ms | 33 |

The 20 / 8 ms policy missed 2.55% of deadlines versus 3.15% for the original settings. Both runners improved on this metric. It still missed 67 deadlines, and even the shorter setting had a guest scan above 100 ms on both hosts. A timer floor does not specify when TCP actually retransmits. These are small, randomized local-network experiments on a persistent connection. Changing both timers together cannot identify which caused a difference. Short timers can also trigger unnecessary retries on longer paths. Keep these settings opt-in.

## Larger guests with no rescue module

The [combined run](https://github.com/LSUDOKO/nine-lives/actions/runs/53109387113) used four vCPUs and 4 GiB per server guest. Before injection we filled 1.5 GiB of guest shared memory with random bytes. The final SHA-256 check, disk readback and TCP identity checks passed in each surviving arm. The monitor was stopped before the selected keeper was killed, so it could not replace the lost process. The [workflow](../../.github/workflows/combined.yml) checks for absence of the optional rescue device.

| Processes killed | Survived | Replies | Disk writes | Max standstill | Max client wait in recovery windows |
|---|---:|---:|---:|---:|---:|
| Original keeper and monitor | 50/50 | 4,206 | 13,894 | 26.147 ms | 76.52 ms |
| Spare keeper and monitor | 50/50 | 4,735 | 17,592 | 27.365 ms | 58.34 ms |
| Monitor only | 50/50 | 6,954 | 17,012 | 32.744 ms | 87.62 ms |
| Both keepers and monitor | 0/1 | Timed out | — | — | — |

Each surviving guest advanced exactly one life per injection. The counter client waited for each response before sending the next request. The fixed-rate client above schedules requests even during a stall. **The sub-100 ms observations in this table do not establish that deadline under fixed arrivals.** The [single-winner design and failure boundary](../2027-01-01-resilience/) also apply here.

## Repeat on the 0.1.30 port

The [corrected workflow](https://github.com/LSUDOKO/nine-lives/actions/runs/53108978486) again recorded 560 positive trials, two stopped controls and 237 reached injections at 26 sites, this time in 237 attempts. A young replacement produced a 180.21 ms client wait. The largest standstill was 136.093 ms during an ordinary monitor kill.

[The first renewal job](https://github.com/LSUDOKO/nine-lives/actions/runs/53108978486/job/164460735505) deliberately exercised the unhealthy canary first. Later, a different guest stood still for 19.370 ms and took 11,844,511,076 ns from the start of handoff through guest verification. The tool stopped the rollout at the 10-second readiness budget and left the remaining rollout targets untouched ([log excerpt](readiness-failure.txt)). The job exited before writing its final JSON. The delay includes the guest probe and synchronous storage checks. The logs do not establish which part caused it.

## What crossed a version boundary?

The upgrade arm started six machines under the published [Nine Lives v0.3.0 monitor](https://github.com/LSUDOKO/nine-lives/blob/v0.3.0/tools/release), based on Virtax 0.1.25, on a host running 0.1.30. It switched them to the 0.1.30 monitor, back to the previous monitor and forward again. The recorded checks found no guest restart or lost block. The repeat recorded a maximum standstill of 121.976 ms and a maximum of 517.096 ms through guest verification. The canary also blocked a deliberately unhealthy rollout. This tests compatible monitor replacement on the same host. It does not establish compatibility for every nested CPU state or a specific security fix.

The [renewal rerun](https://github.com/LSUDOKO/nine-lives/actions/runs/53108978486/job/164462736162) used the same build and limits. All six guests passed. The slowest readiness check took 469.551 ms including handoff. The repeat30 renewal JSON comes from that rerun. A successful repeat does not explain the earlier outlier.
