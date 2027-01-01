# Application continuity · 29 December 2026

These are separate GitHub-hosted runs on nested KVM. Follow the job links for the original logs. Each result below belongs to the named job. A passing job does not imply every other job in its workflow passed.

| Question | Source | Observation |
|---|---|---|
| Can the same SQLite writer keep committing? | [Clean install](https://github.com/LSUDOKO/nine-lives/actions/runs/52507377508) · [log excerpt](try.txt) | One boot and writer, 165 → 352 → 544 → 724 consecutive receipts. Three kills, pauses of 8.5, 10.4 and 18.6 ms. |
| Can an open transfer finish after a kill or build switch? | [Two-VM job](https://github.com/LSUDOKO/nine-lives/actions/runs/52507603974/job/162446063801) · [output](transactions.json) | One session through three kills and two switches. Transfers 1, 3, 4, 5 and 6 committed. Transfer 2 rolled back. The two accounts finished with 9,677 and 323 cents. |
| Does the canary change alone first? | [Renewal job](https://github.com/LSUDOKO/nine-lives/actions/runs/52507383181/job/162444525570) · [output](renew.json) | The first guest passed the boot and disk check. All six switched without a restart. A deliberately broken binary stopped the later rollout. This run used the original background progress probe. |
| Can we switch from the older patched VMM to the newer one and back? | [Upgrade job](https://github.com/LSUDOKO/nine-lives/actions/runs/52508819960/job/162449334497) · [output](upgrade.json) | The six guests switched builds, went back and switched again. Five initial pauses ranged from 15.56 to 20.11 ms, one reached 453.93 ms. This run uses the revised probe and a 5,000 ms test budget. |
| What does the guest pay after it resumes? | [Paired benchmark](https://github.com/LSUDOKO/nine-lives/actions/runs/52508072259/job/162446526159) · [all samples](first-touch.json) | Every first sweep after a kill took longer than every uninterrupted first sweep. The first-sweep difference within a pair had a median of 438.36 ms. |

## Memory access

The [benchmark](../../benchmarks/README.md) samples one byte per 4 KiB across 128 MiB. The **monitor standstill** had a median of 9.95 ms in this run. The **sweep** starts inside the guest after the handoff, a deliberate 100 ms delay and guest command startup. The sweep measurements exclude that setup time.

| 20 samples per arm | First sweep median | First sweep maximum | Immediate repeat median |
|---|---:|---:|---:|
| Uninterrupted | 0.620 ms | 0.809 ms | 0.437 ms |
| After kill | 438.988 ms | 445.084 ms | 0.729 ms |

On a [second runner job](https://github.com/LSUDOKO/nine-lives/actions/runs/52508835536/job/162449103773), the median paired difference was **247.96 ms**. The median first sweep was 248.54 ms after a kill and 0.60 ms in controls. The next sweep after a kill took 0.61 ms in the median. [All 20 repeat pairs](first-touch-repeat.json). The magnitude varies substantially even using the same seed and release.

A service that touches its whole working set after renewal can keep clients waiting after its CPUs resume. Exercise a representative request in the guest readiness check before increasing the batch size. The difference is consistent with a cold working set. The benchmark measures no hardware counters, so it cannot isolate page-table reconstruction from other causes. The time is specific to this host and access pattern.

## Failures worth keeping

- The [first clean install](https://github.com/LSUDOKO/nine-lives/actions/runs/52506650203) selected virtax 0.1.26 despite using the 0.1.25 installer. The monitor refused installation. The [fix](https://github.com/LSUDOKO/nine-lives/commit/09611d9) pins the client and cluster versions.
- The cross-version jobs [here](https://github.com/LSUDOKO/nine-lives/actions/runs/52507383181/job/162444525788) and [here](https://github.com/LSUDOKO/nine-lives/actions/runs/52507603974/job/162446063480) stopped at the before-check on the old guest. The original check sampled a background disk loop for five seconds. No monitor was switched by the failed canary. The logs did not isolate the cause. The [revised probe](https://github.com/LSUDOKO/nine-lives/commit/1ba6fd8) issues its own synced write and readback, checks the service via its network address and reports the exit status.

Run `python3 -m unittest discover -s tests -p test_recorded_transfers.py` from the checkout to check the event order, balances, receipt counts, life counters and benchmark summaries offline.
