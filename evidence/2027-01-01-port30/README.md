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

For live testing, use the [port workflow](../../.github/workflows/port30.yml) on disposable runners. The supported release pin is unchanged. To build locally on a disposable Linux checkout with the [build prerequisites](../../tools/build), run `ports/0.1.30/build`. It writes to `.build/port30/out`. Use a matching Virtax installation. To try the second keeper in a separate disposable checkout, append `benchmarks/dual.diff` once to `ports/0.1.30/monitor.diff` before building. Do not apply it over a separate kernel-rescue patch.
