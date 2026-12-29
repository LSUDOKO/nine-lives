# Engineering review · 29 December 2026

The [rules](https://virtax.dev/hackathon/#rules) ask what the entry does with virtax, how hard the problem is and how well it is built. They publish no numerical scale or weights. The [9.22 assessment](../AI-JUDGING.md) predates several experiments. No official results were available for this comparison.

## What changed the engineering priorities

| Public work inspected | Lesson for Nine Lives |
|---|---|
| [As You Were](https://github.com/StephenSook/as-you-were) covers host kernel panic. Its [bounded model checks](https://github.com/StephenSook/as-you-were/blob/HEAD/models/check.sh) reject unfinished searches and pin state counts. | A stronger failure boundary and explicit state exploration make its difficulty lead plausible. A surviving host and keeper remain requirements here. Test each transition and count the cases examined. |
| [Tributary](https://github.com/fexx301/tributary/blob/HEAD/disk/machine/m10/verify.py) reconstructs disk images and rechecks merge outcomes offline. | Derive balances and receipt order independently of the archived pass flag. Nine Lives has summary artifacts for this experiment, so its replay cannot reconstruct the underlying database. |
| [Headstart](https://github.com/SaltyTaro/headstart) prioritizes memory a guest touched previously. Its [check script](https://github.com/SaltyTaro/headstart/blob/HEAD/check) separates skips from completed checks. | Measure the first useful work separately from VMM standstill. A memory sweep after a kill and a cold wake over remote storage answer different questions. |
| [Afterpoint](https://github.com/CallumMales11/afterpoint-virtax) offers a judge command to inspect control-plane and guest receipts. | Make the existing offline entry point cover the latest two-VM and memory trials without root or a cluster. |

The screen combined the 147 original names with public GitHub searches for `virtax created:>=2026-12-21` and `virtax in:readme hackathon`. Of 168 unique candidates, 166 returned READMEs and 134 of those mentioned “hackathon”. Two README requests returned 404 (mikeseun/virtax-blueprint and Zeddli/control-plane-plugins-for-virtax). Search includes supporting tools and unrelated projects. This was a text screen with selective source inspection, not a census of submissions or independent execution of competitors' tests.

## Does a pause budget protect the client?

Run `./try --offline --budget-ms 100`. Each row uses its own [archived event list](../evidence/2026-12-28-moved). A miss means strictly more than 100 ms.

| Scenario | Recoveries | Pause misses | Wait misses | Wait misses while pause passed |
|---|---:|---:|---:|---:|
| Monitor | 1,000 | 23 | 51 | 28 |
| Mixed | 776 | 0 | 103 | 103 |
| Young replacement | 1,000 | 0 | 166 | 166 |
| Crash signals | 1,000 | 7 | 30 | 23 |

The mixed series also contains 224 keeper-only events. The client window defined in [prove/kills](../prove/kills) can overlap an outstanding request from a previous event. These are diagnostic counts. They neither assign causality nor predict an upgrade's latency.

**Next experiment.** On the same pinned build, randomize an application-specific warmup against no warmup. Hold working set and observer load constant. Record handoff-to-first-success, request delays through the next second and total CPU cost. Retain every timeout and compare paired differences on dedicated and nested hosts separately. A faster second sweep alone could simply mean the warmup moved the same stall earlier.
