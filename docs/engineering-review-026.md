# Nine Lives · fresh AI engineering assessment
29 December 2026 · [Merged checkout 4900887](https://github.com/LSUDOKO/nine-lives/tree/49008875acdae0a9acc63d707ba784109c3a238e)

**9.33/10, 0.37 below 9.70.** This is one informed AI evaluation. I implemented the changes and saw the prior results. It cannot establish an independent ranking or a change from the historical blind panel’s 9.22. I scored the merged checkout and describe the open experiments separately.

I checked the [organizer’s rules](https://virtax.dev/hackathon/#rules) again. The judges assess the engineering across three criteria. The organizers give no numerical weights. I used equal weights and the [repository’s half-point finalist scale](https://github.com/LSUDOKO/nine-lives/blob/4900887/AI-JUDGING.md#how-to-read-the-numbers). I reserve 10 for a convincing demonstration that also addresses the most consequential limitation within the claimed scope.

| Criterion | Score | Review |
|---|---:|---|
| What it does with virtax | 9.5 | The keeper, processor journal, restored device queues and storage sessions permit an in-place monitor change while a guest continues its work. The live ledger and persistent connection show why an operator would use it. Adoption still requires a patched monitor at guest startup and a compatible worker. The new release has a separate build path. |
| How hard the problem is | 9.5 | The code deals with partially executed device accesses, nested monitor failures, asynchronous disk rejoin and a replacement that can itself fail. Demonstrating exact behavior over a larger set of concurrent interrupt, disk and hotplug schedules would add more confidence than a larger count of identical kills. |
| How well it is built | 9.0 | Reproducible fault injection, canary refusal, a broken-build control, byte-level checks and raw request evidence support the claims. The experimental 0.1.26 code on main can restart a deliberately stopped guest after a recovery. That concrete defect costs half a point. The slowest full-probe cases remain variable, the heavy benchmark uses one closed-loop client, and the experimental mapping path still needs broader host coverage. |

The total is 28/30. Fixing the lifecycle problem and validating it would support 28.5/30 or 9.50. Even 29/30 is only 9.67. With this scoring method the first qualifying total is 29.5/30 or 9.83. A different panel or weighting can yield a different result.

## Evidence for the merged checkout

- [The 0.1.25 workflow](https://github.com/LSUDOKO/nine-lives/actions/runs/52597190305) passed after the asset staging merge. [The following evidence merge](https://github.com/LSUDOKO/nine-lives/pull/58) added a heavy-workload trace, documentation and regression tests.
- [Separate kernel probes](https://github.com/LSUDOKO/nine-lives/actions/runs/52597302906/job/162753865222) exercised 1,000 process kills. Of 201,181 requests, 308 were found partially complete, none duplicated and none missing. A separate vhost queue delivered 100 of 100 frames before owner death and zero afterward. That negative result explains the need to recreate the queue. Neither probe measures application RTT.
- [The recorded heavy trial](https://github.com/LSUDOKO/nine-lives/tree/4900887/evidence/2026-12-29-load) kept one socket across 60 events. The two-worker policy recorded 182.61 ms worst request time on a kill and 211.19 ms on a renewal. All ten windows of each kind included a request above 100 ms.
- [The isolated 0.1.26 port](https://github.com/LSUDOKO/nine-lives/pull/54) was already able to handle 30 kills of a 4 GiB guest. Its normal build disables the optional upstream refill helper for protected machines. Retaining the host, memory and keeper is essential. Loss of the entire host is outside this design.

## Comparison with current public work

I checked these repository revisions directly. Their numbers are author-reported. They address different failure boundaries, so I did not rank them by latency or assume that the hackathon team has scored them.

- [As You Were](https://github.com/StephenSook/as-you-were/tree/89ca9233040b33680895f27ad6f0ec878028ea6b) documents 100 host panics on rented hardware, a public pre-test plan and an observer on another server. The strongest improvement Nine Lives could borrow is independent observation and predeclared pass criteria.
- [Cup of Sugar](https://github.com/Marc-Dvci/cup-of-sugar/tree/e752bb0360eea25aec421b0e382d2102a227bbbd) tackles distributed CPU execution, including what happens when a worker vanishes. Its comparison with a small upstream change is a useful model for isolating the value of a patch.
- [Straddle](https://github.com/rmonsur/straddle/tree/521641b62792cc767f796732d8562a8625765b57) tests migration under continuous dirtying and a split guest. A similarly demanding Nine Lives demo would show an externally observed database transaction during monitor replacement under sustained writes.
- [Headstart](https://github.com/SaltyTaro/headstart/tree/6cf856353c151bd18d02884a79c4faadc2887762) reports Valkey request timings during wake and discusses late storage reads. Nine Lives should likewise keep the entire latency distribution visible, including missed deadlines.

## Virtax 0.1.26 failure trials

[PR 59](https://github.com/LSUDOKO/nine-lives/pull/59) generates a [19-job workflow](https://github.com/LSUDOKO/nine-lives/actions/runs/52597318766) from the supported release's proof suite. It runs fresh hosted KVM clusters. This first trial tested the merged port before the shutdown fix. The compatibility check switches the monitor binary on the same cluster. A production cluster upgrade involves additional work outside the trial.

The build passed 297 Rust tests with 98 ignored. Six positive injection jobs survived 560 of 560 events and checked 135,487 disk reads with no errors. Each trial's memory and connection checks passed. The monitor timing for a mixed event covers events that actually stopped the monitor. The client timing is the longest recorded wait overlapping the event window in the proof harness.

| Scenario | Survived | Median pause, ms | Max pause, ms | Max client wait, ms |
|---|---:|---:|---:|---:|
| Monitor kill | 100/100 | 16.252 | 30.222 | 118.97 |
| Injected crash | 100/100 | 15.732 | 64.297 | 85.04 |
| Young monitor | 100/100 | 13.249 | 65.349 | 114.43 |
| Mixed monitor, keeper and heir | 100/100 | 15.976 | 84.186 | 149.90 |
| 4 GiB, 1,536 MiB filled | 100/100 | 17.313 | 24.903 | 78.88 |
| Monitor plus storage | 60/60 | 18.069 | 30.968 | 88.90 |

The longest disk recovery interval was 600.382 ms in the storage trial. The unpatched monitor and simultaneous monitor-plus-keeper loss each stopped the VM and broke the TCP session. These two expected losses are excluded from the survival rate.

The targeted run hit all 26 injection points. It verified 2,668,136 writes and the same number of reads in its ordinary device-access counters. The separate test of a write that crashes the monitor recorded precisely one refused write. Applications requiring that write to complete must detect the failure and recover. The streaming trial covered 50 kills and 21,359 lines. The two-guest ledger recorded five committed transfers and one rollback, ending with balances of 9,677 and 323. Both six-guest rollouts tested a broken build, and the cross-version job also tested rollback. The longest forward pauses were 22.823 and 55.117 ms respectively.

### The failure that changed the assessment

The [first lifecycle run](https://github.com/LSUDOKO/nine-lives/actions/runs/52597318766/job/162757592815) passed 13 stages including hibernation and wake. A stop after recovery timed out after 300 seconds. The guest then appeared to be running when it should have been off. The logs showed a sequence of aborts and attempted recoveries during shutdown. The monitor's completion flag was being set after a start. A recovered monitor instead takes the restore path, leaving it marked as still taking ownership. When the VM was dropped, the keeper could interpret this as an incomplete handoff.

[The correction](https://github.com/LSUDOKO/nine-lives/commit/1624d29) marks the replacement settled inside the successful restore path while the state lock is held. [PR 62](https://github.com/LSUDOKO/nine-lives/pull/62) checks the patched Rust source before a replay and preserves stack traces during long lifecycle tests. I verified locally that the new source check rejects the old placement. The original 0.1.25 code already placed this flag in restore.

### Corrected 0.1.26 result

[A second run of the original binary](https://github.com/LSUDOKO/nine-lives/actions/runs/52599792251/job/162762410540) reproduced both failures. The [corrected build](https://github.com/LSUDOKO/nine-lives/actions/runs/52600197343) passed all 19 jobs, including [15 of 15 lifecycle steps](https://github.com/LSUDOKO/nine-lives/actions/runs/52600197343/job/162765701801). Six positive scenarios survived 560 of 560 events with 138,600 verified disk reads. Both negative controls stopped. The targeted job covered all 26 sites. Of 240 attempts, 237 reached their trigger and survived. Three attempts missed the intended write timing. The separate crashing-write test still refused one write.

| Scenario | Survived | Median pause, ms | Max pause, ms | Max client wait, ms |
|---|---:|---:|---:|---:|
| Monitor kill | 100/100 | 16.277 | 98.696 | 110.00 |
| Injected crash | 100/100 | 17.606 | 36.904 | 63.24 |
| Young monitor | 100/100 | 15.573 | 93.238 | 256.06 |
| Mixed monitor, keeper and heir | 100/100 | 17.863 | 49.747 | 125.58 |
| 4 GiB, 1,536 MiB filled | 100/100 | 18.076 | 29.257 | 115.48 |
| Monitor plus storage | 60/60 | 13.624 | 35.226 | 43.53 |

**Provisional score for PR 59 is 9.50/10**, 0.20 short of 9.70. The repeatable shutdown fix raises my build assessment to 9.5. The runs used different hosts, so the timing differences cannot establish that the fix changed speed. All six scenarios had a maximum monitor pause below 100 ms. Four had a client wait over 100 ms.

## Client request deadlines under load

These experimental workflows ran against the 0.1.26 port before the lifecycle correction. No lifecycle conclusion is drawn from them. The guest checks one byte per page across 128 MiB on every request while two threads hash data and a third performs 256 KiB direct writes, fdatasync and readback. A separate VM sends the next request 10 ms after the prior reply. It never retries or reconnects. A window starts before the handoff and runs until at least one second after confirmation. This measures round-trip times including requests in flight. The closed loop can miss pauses between requests. These are maxima of small samples, without a fleet-wide percentile guarantee.

[PR 60](https://github.com/LSUDOKO/nine-lives/pull/60) adapts the two and four worker mapping policies to the port and adds an opt-in guest page bitmap. The guest exports one flag per guest page. The hint identifies the pages used by the checked sweep without containing the data itself. The VMM only maps pages inside its own base RAM. A stale hint can leave the guest to fault in pages on demand. This requires cooperation from a privileged guest and offline vCPU slots. The [first run](https://github.com/LSUDOKO/nine-lives/actions/runs/52597782311/job/162755505944) recorded 5,735 requests and 24,074 verified disk write/read pairs across 60 events.

| Mapping policy | Event | Median peak RTT, ms | Max RTT, ms | Max pause, ms | Requests at or above 100 ms |
|---|---|---:|---:|---:|---:|
| Full, two workers | kill | 98.84 | 114.66 | 44.81 | 5/885 |
| Full, two workers | renew | 117.93 | 137.83 | 35.38 | 7/1039 |
| Full, four workers | kill | 108.10 | 134.72 | 39.23 | 7/874 |
| Full, four workers | renew | 119.18 | 154.26 | 63.53 | 8/1017 |
| Hint, four workers | kill | 101.98 | 141.24 | 67.03 | 6/879 |
| Hint, four workers | renew | 107.27 | 129.75 | 38.48 | 6/1041 |

[PR 61](https://github.com/LSUDOKO/nine-lives/pull/61) measures the same declared pages with two background workers, four background workers or four workers before resuming execution. The [second run](https://github.com/LSUDOKO/nine-lives/actions/runs/52599401191/job/162761081601) recorded 6,422 timed requests and 30,074 synced disk write/read pairs. Median peak is the median of ten per-event maxima.

| Mapping policy | Event | Median peak RTT, ms | Max RTT, ms | Max pause, ms | Requests at or above 100 ms |
|---|---|---:|---:|---:|---:|
| Hint, two workers | kill | 139.15 | 149.74 | 26.79 | 9/937 |
| Hint, two workers | renew | 134.80 | 159.37 | 23.48 | 10/1186 |
| Hint, four workers | kill | 137.91 | 167.86 | 28.08 | 10/956 |
| Hint, four workers | renew | 139.29 | 168.14 | 25.13 | 10/1235 |
| Hint, pre-resume | kill | 133.83 | 154.88 | 54.34 | 9/949 |
| Hint, pre-resume | renew | 141.77 | 179.19 | 56.72 | 9/1159 |

**Every policy missed the strict 100 ms target.** The most favorable worst-case result across both event types on the first runner was 137.83 ms with two full-range workers. The lowest maximum on the second runner was 159.37 ms with two hinted workers. The same four-worker hinted mode varied across runners. The trials do not establish a portable winner. No default was changed.

To check an archived trace from PR 61, run `python3 benchmarks/tail_budget.py schedule.json --mode duo --under-ms 100`. The command reports all late sequence numbers and returns 1 for a missed budget, 0 for success and 2 for invalid evidence. Use `early` or `hinted` for other policies in that file. The earlier `hinted.json` trace supports `balanced`, `overlap` and `hinted`. The deadline compares integer nanoseconds before rounding. A reply at exactly 100 ms fails.


## What would improve the score

Prioritize [PR 59](https://github.com/LSUDOKO/nine-lives/pull/59) and its [regression coverage](https://github.com/LSUDOKO/nine-lives/pull/62). Keep the mapping experiments in PRs 60 and 61 opt-in. Across both experiments, 96 of 12,157 requests took at least 100 ms. A short period with the CPUs stopped does not guarantee a quick reply. Measure scheduling delay, guest page faults and disk rejoin separately on the slow requests before tuning worker counts further.

Repeat the heavy trials on the corrected binary with a randomized baseline on each host. Drive requests at a fixed rate from a second host to capture backlog. Record timeouts, duplicated writes and missing replies along with the maximum. Exercise stop and device changes while replacing the monitor under sustained writes. These tests would make the operational claims easier for an independent judge to verify.
