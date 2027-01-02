> Historical review. Scores are unofficial. See [current evidence](README.md) for later changes.

# Nine Lives · AI judging and competitor review
[Follow-up review of Virtax 0.1.26, the shutdown fix and request deadlines](docs/engineering-review-026.md)


**29 December 2026 · Unofficial engineering review**

Nine Lives finished **second of 147** in the short screening and **first of 21** in the detailed round. The lead over [As You Were](https://github.com/StephenSook/as-you-were) was **0.11/10**. Claude and DeepSeek tied the two. Gemini gave Nine Lives one extra point across its three marks. The evidence supports a close race. These are unofficial model opinions on public material. Submission status and eligibility are unknown.

[Follow-up engineering review](docs/review-update.md) · [Project gaps](#where-nine-lives-lags) · [LabFork](#labfork-comparison) · [Finalists](#final-round) · [All 147 repositories](#screening) · [Review method](#review-method) · [Finalist comments](#finalist-comments)

## Where Nine Lives lags

| Finalist | Virtax use | Difficulty | Build quality | Mean |
|---|---:|---:|---:|---:|
| Nine Lives | 9.17 | 9.33 | 9.17 | 9.22 |
| As You Were | 9.00 | 9.67 | 8.67 | 9.11 |

**Technical difficulty is the only official criterion where Nine Lives trails its closest rival.** As You Were reports surviving host kernel panics on a rented server. Nine Lives survives a narrower failure and offers planned VMM replacement. Compare the failure boundaries before comparing recovery times. The two projects time different things.

**Ease of running was the weakest diagnostic** at 7.83/10, with ratings from 6.5 to 9.5. Usefulness averaged 8.50. The reviewers saw the public checkout before the local changes below. No reviewer has measured how those changes affect scores.

### Engineering update after scoring

[Five stacked pull requests](https://github.com/LSUDOKO/nine-lives/pulls?q=is%3Apr+is%3Amerged) now cover [the live demo](https://github.com/LSUDOKO/nine-lives/pull/40), [guarded renewal](https://github.com/LSUDOKO/nine-lives/pull/41), [two-VM SQLite transfers](https://github.com/LSUDOKO/nine-lives/pull/42), [first-touch benchmarking](https://github.com/LSUDOKO/nine-lives/pull/43) and [raw results](https://github.com/LSUDOKO/nine-lives/pull/44). They are separate from the original public snapshot. No new ratings have been assigned.

- The [clean install](https://github.com/LSUDOKO/nine-lives/actions/runs/52507377508) produced 724 consecutive receipts from one SQLite writer through three kills.
- The [ledger trial](https://github.com/LSUDOKO/nine-lives/actions/runs/52507603974/job/162446063801) recorded five committed transfers and one rollback over one TCP session, including two live switches between different binaries built from the same source.
- The [cross-version trial](https://github.com/LSUDOKO/nine-lives/actions/runs/52508819960/job/162449334497) passed on six guests. One pause was 453.9 ms. The revised readiness check ran inside the canary. A later operator fix waits for the replacement keeper to become visible before continuing.
- The [paired benchmark](evidence/2026-12-29-transfers/README.md) now measures the guest's first memory sweep. Two jobs recorded medians of 439 ms and 249 ms after a kill versus about 0.6 ms without a kill. This makes a representative application readiness probe especially important. The measurement does not isolate page-table costs.
- Dedicated hardware results, newer-release compatibility and a measured reduction in first-touch cost remain open. The fresh installer now pins 0.1.25. This does not establish 0.1.26 support.

### Priorities at the time of judging

| Priority | Gap | Evidence that would address it |
|---|---|---|
| 1 | A judge needs disposable KVM hardware for the live demo. | Run [the SQLite demo](try) on a clean x86-64 Ubuntu 26.04 host. Save the run URL, unchanged boot and writer IDs, increasing receipt counts and integrity results after all three kills. Keep the offline route clearly labeled. |
| 2 | The reason to deploy this even without a crash needs a concrete example. | Demonstrate [a staged renewal](prove/renew) with a busy database. Show one canary, a healthy client, a deliberately broken build, fallback and the remaining fleet left alone. Include the pause budget and the actual client wait. |
| 3 | Nested KVM makes timing hard to generalize. | Repeat the same pinned build and workload on dedicated hardware. Report sample sizes, p50, p99 and maximum for both monitor standstill and client wait. Keep the slow cases in the dataset. |
| 4 | Reviewers questioned post-recovery page-table costs. | Measure first access to a large working set after recovery against an uninterrupted control. Report the first second of client latency separately. The existing measurements alone do not establish the cause of a stall. |
| 5 | The patch targets virtax 0.1.25 on x86-64. | Document the supported release and reproduce the upgrade path before claiming compatibility with other builds. Explicitly disclose host failure, simultaneous keeper loss and OOM limits. |

### What the project already shows

- **Planned updates.** [Six-machine upgrade data](evidence/2026-12-28-moved/upgrade.json) records five pauses between 20.3 and 27.1 ms and one of 115.5 ms. The [renewal proof](evidence/2026-12-28-moved/renew.json) also checks that a failing build stops the rollout. Describe this as a tested upgrade between patched builds.
- **Recovery.** In [1,000 monitor kills](evidence/2026-12-28-moved/nine-monitor.json), median standstill was 14.4 ms, p99 was 156.8 ms and the longest client wait was 255.8 ms. The 4,000 total includes three other scenarios. The [dual-loss control](evidence/2026-12-28-moved/nine-both.json) stopped the guest.
- **Verification after scoring.** The current checkout includes [a short video](docs/media/demo.mp4). Local verification covered 32 Python tests and 37 site tests. See the pull requests for the latest GitHub checks.

From the repository root, these checks need no VM installation.

```sh
./try --offline
python3 -m unittest discover -s tests
```

The first command checks recorded data. The second runs local tests. Running plain `./try` modifies the host and belongs on a disposable server.

## LabFork comparison

The focused review used longer excerpts. It does not change either screening rank. The final two columns are diagnostics outside the official ranking.

| Project | Reviewer | Virtax | Difficulty | Build | Engineering mean | Usefulness | Ease |
|---|---|---:|---:|---:|---:|---:|---:|
| Nine Lives | Claude | 9.50 | 9.50 | 9.50 | 9.50 | 8.00 | 7.50 |
| Nine Lives | Antigravity | 9.50 | 9.50 | 9.00 | 9.33 | 8.50 | 6.50 |
| Nine Lives | OpenCode | 9.50 | 9.50 | 9.50 | 9.50 | 9.00 | 9.50 |
| Nine Lives | **Mean** | 9.50 | 9.50 | 9.33 | 9.44 | 8.50 | 7.83 |
| LabFork | Claude | 8.50 | 7.50 | 9.00 | 8.33 | 8.50 | 6.50 |
| LabFork | Antigravity | 7.00 | 6.00 | 8.00 | 7.00 | 8.00 | 8.00 |
| LabFork | OpenCode | 8.50 | 8.50 | 9.00 | 8.67 | 8.50 | 8.00 |
| LabFork | **Mean** | 8.00 | 7.33 | 8.67 | 8.00 | 8.33 | 7.50 |

LabFork's short packet missed some of its Kubernetes lab measurements. The focused comparison is more informative for these two projects. See [LabFork](https://github.com/lucab85/labfork) and [Nine Lives](https://github.com/LSUDOKO/nine-lives).

### Reading the tables

Each reviewer column shows **virtax use / technical difficulty / build quality** in that order. All marks are out of ten. The mean gives each of the nine marks equal weight. Shared ranks are ties. A dagger (†) marks a repository whose README and description did not mention a hackathon. A mention alone cannot confirm submission.

## Final round

| Rank | ID | GitHub repository | Mean | Claude | Antigravity | OpenCode |
|---:|---|---|---:|---|---|---|
| 1 | F18 | [LSUDOKO/nine-lives](https://github.com/LSUDOKO/nine-lives) | 9.22 | 9 / 9.5 / 9.5 | 9.5 / 9.5 / 9 | 9 / 9 / 9 |
| 2 | F09 | [StephenSook/as-you-were](https://github.com/StephenSook/as-you-were) | 9.11 | 9 / 10 / 9 | 9 / 9.5 / 8.5 | 9 / 9.5 / 8.5 |
| 3 | F08 | [fexx301/tributary](https://github.com/fexx301/tributary) | 8.89 | 8 / 9.5 / 9 | 8.5 / 9 / 8.5 | 9.5 / 9.5 / 8.5 |
| 3 | F06 | [SaltyTaro/headstart](https://github.com/SaltyTaro/headstart) | 8.89 | 9 / 9 / 8.5 | 9 / 9 / 8 | 9 / 9.5 / 9 |
| 5 | F20 | [JahanzaibMohsin9/ramify](https://github.com/JahanzaibMohsin9/ramify) | 8.83 | 9 / 9 / 9 | 9 / 8.5 / 8.5 | 9 / 9 / 8.5 |
| 5 | F07 | [rmonsur/straddle](https://github.com/rmonsur/straddle) | 8.83 | 9 / 9.5 / 8 | 9 / 9.5 / 7.5 | 9 / 9.5 / 8.5 |
| 7 | F11 | [duongnq2798/later](https://github.com/duongnq2798/later) | 8.78 | 8.5 / 9 / 9 | 8.5 / 8.5 / 8.5 | 9 / 9.5 / 8.5 |
| 7 | F12 | [Marc-Dvci/cup-of-sugar](https://github.com/Marc-Dvci/cup-of-sugar) | 8.78 | 9 / 10 / 8 | 9 / 9.5 / 7.5 | 9 / 9.5 / 7.5 |
| 9 | F21 | [iamrobertmoore/virtax-rewind](https://github.com/iamrobertmoore/virtax-rewind) | 8.72 | 8.5 / 8.5 / 9 | 9 / 8.5 / 8.5 | 9 / 9 / 8.5 |
| 10 | F01 | [Sacura1/samewire](https://github.com/Sacura1/samewire) † | 8.67 | 9 / 9 / 8.5 | 8.5 / 8.5 / 8 | 9 / 9 / 8.5 |
| 11 | F04 | [iftikar0016/ferry](https://github.com/iftikar0016/ferry) | 8.61 | 9 / 9 / 8.5 | 8 / 8.5 / 7 | 9.5 / 9.5 / 8.5 |
| 12 | F15 | [nikolas-sapa/virtax-hackathon](https://github.com/nikolas-sapa/virtax-hackathon) | 8.56 | 8.5 / 8.5 / 8.5 | 8 / 8.5 / 8.5 | 8.5 / 9.5 / 8.5 |
| 13 | F14 | [edycutjong/earlyriser](https://github.com/edycutjong/earlyriser) | 8.50 | 8.5 / 8.5 / 8 | 8.5 / 8.5 / 7.5 | 9 / 9.5 / 8.5 |
| 14 | F10 | [Manuel-dev01/vxlet](https://github.com/Manuel-dev01/vxlet) | 8.44 | 9 / 8 / 8.5 | 8.5 / 7.5 / 8 | 9 / 9 / 8.5 |
| 15 | F19 | [itssaharsh/whodunit](https://github.com/itssaharsh/whodunit) | 8.39 | 7.5 / 9 / 8 | 8 / 8.5 / 8 | 8.5 / 9.5 / 8.5 |
| 15 | F03 | [Pavilion-devs/touchdown](https://github.com/Pavilion-devs/touchdown) † | 8.39 | 8 / 8 / 9 | 8 / 7.5 / 8 | 9 / 9 / 9 |
| 17 | F13 | [Oluwatimothy/hotfix](https://github.com/Oluwatimothy/hotfix) † | 8.28 | 8 / 9 / 7.5 | 8 / 8.5 / 7.5 | 9 / 9 / 8 |
| 18 | F16 | [mryavascann/aftersync](https://github.com/mryavascann/aftersync) | 8.22 | 8.5 / 8.5 / 8.5 | 8 / 8 / 8 | 8 / 8 / 8.5 |
| 19 | F05 | [shiran-yu/virtax-sentry](https://github.com/shiran-yu/virtax-sentry) | 8.17 | 7.5 / 7.5 / 8 | 8.5 / 8 / 8.5 | 8.5 / 8.5 / 8.5 |
| 20 | F02 | [VladimirRadev/understudy](https://github.com/VladimirRadev/understudy) | 8.11 | 9 / 9 / 8 | 8 / 7.5 / 7 | 8.5 / 8.5 / 7.5 |
| 21 | F17 | [softalpha0/Forklore](https://github.com/softalpha0/Forklore) | 7.83 | 8 / 7.5 / 8.5 | 7.5 / 7 / 7.5 | 8 / 8.5 / 8 |

## Screening

| Rank | ID | GitHub repository | Mean | Claude | Antigravity | OpenCode |
|---:|---|---|---:|---|---|---|
| 1 | P077 | [StephenSook/as-you-were](https://github.com/StephenSook/as-you-were) | 9.67 | 10 / 10 / 10 | 10 / 10 / 10 | 9 / 10 / 8 |
| 2 | P140 | [LSUDOKO/nine-lives](https://github.com/LSUDOKO/nine-lives) | 9.44 | 10 / 10 / 9 | 10 / 10 / 9 | 9 / 10 / 8 |
| 3 | P012 | [fexx301/tributary](https://github.com/fexx301/tributary) | 9.33 | 9 / 10 / 9 | 10 / 10 / 9 | 9 / 10 / 8 |
| 4 | P064 | [edycutjong/earlyriser](https://github.com/edycutjong/earlyriser) | 9.22 | 10 / 9 / 9 | 10 / 10 / 9 | 9 / 9 / 8 |
| 4 | P075 | [mryavascann/aftersync](https://github.com/mryavascann/aftersync) | 9.22 | 9 / 9 / 9 | 10 / 9 / 9 | 9 / 10 / 9 |
| 6 | P040 | [Manuel-dev01/vxlet](https://github.com/Manuel-dev01/vxlet) | 9.11 | 9 / 9 / 9 | 10 / 10 / 9 | 9 / 9 / 8 |
| 6 | P059 | [Marc-Dvci/cup-of-sugar](https://github.com/Marc-Dvci/cup-of-sugar) | 9.11 | 10 / 10 / 8 | 10 / 10 / 8 | 9 / 10 / 7 |
| 6 | P058 | [Oluwatimothy/hotfix](https://github.com/Oluwatimothy/hotfix) † | 9.11 | 9 / 10 / 9 | 9 / 10 / 8 | 9 / 10 / 8 |
| 9 | P023 | [iftikar0016/ferry](https://github.com/iftikar0016/ferry) | 9.00 | 9 / 9 / 9 | 9 / 10 / 9 | 9 / 9 / 8 |
| 9 | P020 | [JahanzaibMohsin9/ramify](https://github.com/JahanzaibMohsin9/ramify) | 9.00 | 9 / 9 / 9 | 10 / 9 / 9 | 9 / 9 / 8 |
| 9 | P138 | [rmonsur/straddle](https://github.com/rmonsur/straddle) | 9.00 | 10 / 10 / 8 | 10 / 10 / 7 | 9 / 10 / 7 |
| 12 | P038 | [duongnq2798/later](https://github.com/duongnq2798/later) | 8.89 | 9 / 9 / 9 | 9 / 9 / 9 | 9 / 9 / 8 |
| 12 | P123 | [nikolas-sapa/virtax-hackathon](https://github.com/nikolas-sapa/virtax-hackathon) | 8.89 | 8 / 9 / 9 | 9 / 10 / 9 | 9 / 9 / 8 |
| 12 | P134 | [SaltyTaro/headstart](https://github.com/SaltyTaro/headstart) | 8.89 | 10 / 9 / 9 | 10 / 10 / 8 | 8 / 9 / 7 |
| 12 | P021 | [VladimirRadev/understudy](https://github.com/VladimirRadev/understudy) | 8.89 | 9 / 10 / 9 | 10 / 10 / 8 | 8 / 9 / 7 |
| 16 | P105 | [itssaharsh/whodunit](https://github.com/itssaharsh/whodunit) | 8.78 | 9 / 9 / 9 | 9 / 9 / 8 | 9 / 9 / 8 |
| 16 | P133 | [shiran-yu/virtax-sentry](https://github.com/shiran-yu/virtax-sentry) | 8.78 | 9 / 8 / 9 | 9 / 9 / 9 | 9 / 9 / 8 |
| 18 | P033 | [iamrobertmoore/virtax-rewind](https://github.com/iamrobertmoore/virtax-rewind) | 8.67 | 9 / 9 / 8 | 10 / 9 / 9 | 8 / 9 / 7 |
| 18 | P115 | [Pavilion-devs/touchdown](https://github.com/Pavilion-devs/touchdown) † | 8.67 | 8 / 8 / 9 | 9 / 9 / 9 | 9 / 9 / 8 |
| 18 | P135 | [Sacura1/samewire](https://github.com/Sacura1/samewire) † | 8.67 | 9 / 9 / 8 | 9 / 9 / 8 | 9 / 9 / 8 |
| 18 | P039 | [softalpha0/Forklore](https://github.com/softalpha0/Forklore) | 8.67 | 8 / 8 / 9 | 9 / 9 / 9 | 9 / 9 / 8 |
| 22 | P043 | [0Smallcat0/virtax-rewind](https://github.com/0Smallcat0/virtax-rewind) † | 8.56 | 9 / 9 / 8 | 10 / 9 / 9 | 8 / 8 / 7 |
| 22 | P083 | [agadape/virtax-hackathon](https://github.com/agadape/virtax-hackathon) | 8.56 | 8 / 9 / 8 | 9 / 9 / 8 | 9 / 9 / 8 |
| 22 | P002 | [amdonatusprince/retcon](https://github.com/amdonatusprince/retcon) | 8.56 | 9 / 8 / 8 | 9 / 9 / 8 | 9 / 9 / 8 |
| 22 | P034 | [foggysteam/virtax-entry](https://github.com/foggysteam/virtax-entry) | 8.56 | 9 / 9 / 8 | 9 / 9 / 7 | 9 / 9 / 8 |
| 22 | P057 | [gifarz/vxpg](https://github.com/gifarz/vxpg) | 8.56 | 9 / 9 / 7 | 9 / 9 / 8 | 9 / 9 / 8 |
| 22 | P028 | [tejas0111/virtax-python](https://github.com/tejas0111/virtax-python) | 8.56 | 8 / 8 / 8 | 9 / 9 / 9 | 9 / 9 / 8 |
| 28 | P094 | [AryanMashalkar/vx-karpenter](https://github.com/AryanMashalkar/vx-karpenter) | 8.44 | 8 / 7 / 8 | 9 / 9 / 9 | 9 / 9 / 8 |
| 28 | P026 | [TheWeirdDee/midstep](https://github.com/TheWeirdDee/midstep) | 8.44 | 8 / 7 / 9 | 9 / 8 / 9 | 9 / 9 / 8 |
| 30 | P125 | [caelum0x/underglass](https://github.com/caelum0x/underglass) | 8.33 | 9 / 8 / 8 | 9 / 9 / 8 | 8 / 9 / 7 |
| 30 | P111 | [linoxbt/Akuda](https://github.com/linoxbt/Akuda) | 8.33 | 7 / 8 / 9 | 8 / 8 / 9 | 9 / 8 / 9 |
| 30 | P003 | [PeytonLi/virtax](https://github.com/PeytonLi/virtax) Keyring | 8.33 | 8 / 7 / 8 | 10 / 8 / 8 | 9 / 9 / 8 |
| 30 | P086 | [rhedwan/multiverse](https://github.com/rhedwan/multiverse) | 8.33 | 9 / 9 / 8 | 9 / 9 / 7 | 8 / 9 / 7 |
| 30 | P017 | [VuBui6667/cleave](https://github.com/VuBui6667/cleave) | 8.33 | 9 / 9 / 8 | 9 / 9 / 8 | 8 / 8 / 7 |
| 30 | P042 | [zalana28/mitosis](https://github.com/zalana28/mitosis) | 8.33 | 8 / 8 / 7 | 9 / 9 / 8 | 9 / 9 / 8 |
| 30 | P117 | [ZonaHu/forkmount](https://github.com/ZonaHu/forkmount) | 8.33 | 9 / 8 / 8 | 9 / 9 / 8 | 8 / 9 / 7 |
| 37 | P130 | [Alafedoyinsola/virtax-csi](https://github.com/Alafedoyinsola/virtax-csi) | 8.22 | 8 / 8 / 8 | 9 / 9 / 8 | 8 / 9 / 7 |
| 37 | P029 | [alexandrubala/RewindLens](https://github.com/alexandrubala/RewindLens) | 8.22 | 8 / 8 / 8 | 8 / 8 / 8 | 9 / 9 / 8 |
| 37 | P015 | [BashaarJavaid/rewind](https://github.com/BashaarJavaid/rewind) | 8.22 | 9 / 9 / 8 | 10 / 10 / 8 | 7 / 7 / 6 |
| 37 | P107 | [Gokuljawahar/twin-check](https://github.com/Gokuljawahar/twin-check) | 8.22 | 8 / 8 / 8 | 9 / 9 / 8 | 8 / 9 / 7 |
| 37 | P128 | [janitestkr-collab/sluice](https://github.com/janitestkr-collab/sluice) | 8.22 | 8 / 7 / 7 | 9 / 9 / 8 | 9 / 9 / 8 |
| 37 | P112 | [OoJae/virtax](https://github.com/OoJae/virtax) Outlive | 8.22 | 10 / 10 / 8 | 9 / 10 / 4 | 8 / 9 / 6 |
| 37 | P047 | [swiftbotlabs/blackout](https://github.com/swiftbotlabs/blackout) | 8.22 | 8 / 8 / 9 | 9 / 9 / 8 | 8 / 8 / 7 |
| 44 | P102 | [Alvinagustus/awayctl](https://github.com/Alvinagustus/awayctl) | 8.11 | 8 / 7 / 7 | 9 / 9 / 7 | 9 / 10 / 7 |
| 44 | P010 | [bejenaru1/warmfork](https://github.com/bejenaru1/warmfork) | 8.11 | 8 / 8 / 8 | 9 / 9 / 8 | 8 / 8 / 7 |
| 44 | P048 | [sameerbandaru/fission](https://github.com/sameerbandaru/fission) | 8.11 | 8 / 8 / 8 | 9 / 9 / 8 | 8 / 9 / 6 |
| 44 | P022 | [satanrayshe/splitbrain](https://github.com/satanrayshe/splitbrain) | 8.11 | 8 / 8 / 8 | 9 / 9 / 8 | 8 / 8 / 7 |
| 44 | P068 | [toufiqfarhan0/virtax-h](https://github.com/toufiqfarhan0/virtax-h) | 8.11 | 8 / 8 / 6 | 9 / 9 / 7 | 9 / 10 / 7 |
| 44 | P013 | [yablokolabs/majorframe](https://github.com/yablokolabs/majorframe) | 8.11 | 9 / 9 / 8 | 9 / 9 / 7 | 8 / 8 / 6 |
| 50 | P082 | [bO-05/virtax-keygate](https://github.com/bO-05/virtax-keygate) † | 8.00 | 8 / 7 / 8 | 9 / 8 / 8 | 9 / 8 / 7 |
| 50 | P121 | [Bsh54/savepoint](https://github.com/Bsh54/savepoint) | 8.00 | 8 / 8 / 8 | 9 / 8 / 8 | 8 / 8 / 7 |
| 50 | P093 | [GGGODLIN/holdfast](https://github.com/GGGODLIN/holdfast) | 8.00 | 9 / 8 / 8 | 9 / 9 / 7 | 8 / 8 / 6 |
| 50 | P127 | [Mahrez-cmd/rhod](https://github.com/Mahrez-cmd/rhod) | 8.00 | 9 / 8 / 8 | 8 / 8 / 8 | 8 / 8 / 7 |
| 50 | P067 | [maziazi-labs/virtax-restore-drill](https://github.com/maziazi-labs/virtax-restore-drill) † | 8.00 | 8 / 7 / 8 | 9 / 8 / 8 | 8 / 8 / 8 |
| 50 | P141 | [nwabu001/headroom](https://github.com/nwabu001/headroom) | 8.00 | 9 / 8 / 8 | 9 / 8 / 7 | 8 / 8 / 7 |
| 50 | P024 | [rafaelqas/virtax-declarative](https://github.com/rafaelqas/virtax-declarative) | 8.00 | 7 / 7 / 9 | 8 / 7 / 9 | 9 / 8 / 8 |
| 50 | P051 | [udirobert/tributary](https://github.com/udirobert/tributary) | 8.00 | 7 / 7 / 7 | 9 / 8 / 8 | 9 / 9 / 8 |
| 58 | P071 | [Modemola/Virtax](https://github.com/Modemola/Virtax) | 7.89 | 9 / 8 / 8 | 8 / 7 / 8 | 8 / 8 / 7 |
| 58 | P096 | [nightloom-dev/virtex-agent](https://github.com/nightloom-dev/virtex-agent) | 7.89 | 9 / 10 / 7 | 8 / 10 / 6 | 7 / 10 / 4 |
| 58 | P124 | [Sohamkhrt/parallax](https://github.com/Sohamkhrt/parallax) | 7.89 | 8 / 7 / 8 | 9 / 8 / 8 | 8 / 8 / 7 |
| 61 | P027 | [Dad872/virtax-merge-feasibility](https://github.com/Dad872/virtax-merge-feasibility) | 7.78 | 8 / 8 / 7 | 9 / 10 / 7 | 7 / 8 / 6 |
| 61 | P113 | [kabirrajsingh/kiln](https://github.com/kabirrajsingh/kiln) | 7.78 | 8 / 7 / 7 | 9 / 8 / 8 | 8 / 8 / 7 |
| 61 | P146 | [Robotmac01/twin](https://github.com/Robotmac01/twin) | 7.78 | 8 / 7 / 8 | 9 / 8 / 8 | 8 / 7 / 7 |
| 64 | P116 | [akhilgurrala1-hub/virtax-fold](https://github.com/akhilgurrala1-hub/virtax-fold) | 7.67 | 9 / 9 / 7 | 8 / 9 / 4 | 8 / 9 / 6 |
| 64 | P143 | [BhigC/pgvx](https://github.com/BhigC/pgvx) | 7.67 | 8 / 7 / 6 | 8 / 7 / 7 | 9 / 9 / 8 |
| 64 | P098 | [itsolaph/warmbranch](https://github.com/itsolaph/warmbranch) | 7.67 | 8 / 7 / 7 | 9 / 7 / 8 | 8 / 8 / 7 |
| 64 | P018 | [lutimize/vxdock](https://github.com/lutimize/vxdock) | 7.67 | 9 / 8 / 7 | 8 / 7 / 6 | 8 / 9 / 7 |
| 64 | P006 | [Sauer-gao/mayfly](https://github.com/Sauer-gao/mayfly) | 7.67 | 8 / 7 / 8 | 8 / 7 / 8 | 8 / 8 / 7 |
| 69 | P070 | [anandh8x/openvault](https://github.com/anandh8x/openvault) | 7.56 | 8 / 8 / 7 | 8 / 8 / 7 | 8 / 8 / 6 |
| 69 | P088 | [anderson20262/lid](https://github.com/anderson20262/lid) | 7.56 | 9 / 9 / 7 | 8 / 9 / 6 | 7 / 9 / 4 |
| 69 | P079 | [beyond-vibe/offshoot](https://github.com/beyond-vibe/offshoot) | 7.56 | 8 / 7 / 8 | 8 / 7 / 7 | 8 / 8 / 7 |
| 69 | P139 | [breakneo/vxsandbox](https://github.com/breakneo/vxsandbox) | 7.56 | 8 / 8 / 7 | 8 / 8 / 7 | 8 / 8 / 6 |
| 69 | P109 | [Paulos-ui/selfsame](https://github.com/Paulos-ui/selfsame) | 7.56 | 8 / 7 / 8 | 8 / 7 / 7 | 8 / 8 / 7 |
| 69 | P144 | [rainman456/aegis-vx](https://github.com/rainman456/aegis-vx) † | 7.56 | 7 / 7 / 7 | 8 / 8 / 8 | 8 / 8 / 7 |
| 69 | P069 | [Shenhan01-sys/uchron](https://github.com/Shenhan01-sys/uchron) | 7.56 | 9 / 8 / 8 | 9 / 9 / 7 | 6 / 7 / 5 |
| 69 | P011 | [vayungodara/mutfork](https://github.com/vayungodara/mutfork) | 7.56 | 8 / 7 / 8 | 8 / 7 / 7 | 8 / 8 / 7 |
| 77 | P074 | [17291856/noreturn](https://github.com/17291856/noreturn) | 7.44 | 8 / 8 / 7 | 8 / 9 / 6 | 7 / 8 / 6 |
| 77 | P080 | [Ankith-m1006/tally](https://github.com/Ankith-m1006/tally) | 7.44 | 8 / 7 / 7 | 8 / 7 / 8 | 8 / 7 / 7 |
| 77 | P030 | [antoine-olivier/twicedead](https://github.com/antoine-olivier/twicedead) | 7.44 | 8 / 8 / 6 | 8 / 8 / 6 | 8 / 9 / 6 |
| 77 | P032 | [ChetanThapliyal/dirty-pages](https://github.com/ChetanThapliyal/dirty-pages) | 7.44 | 8 / 7 / 8 | 8 / 7 / 7 | 8 / 8 / 6 |
| 77 | P108 | [helenn-szn/Rewind](https://github.com/helenn-szn/Rewind) | 7.44 | 8 / 7 / 7 | 8 / 7 / 7 | 8 / 8 / 7 |
| 77 | P078 | [justrach/hackerman](https://github.com/justrach/hackerman) | 7.44 | 8 / 7 / 7 | 8 / 7 / 7 | 8 / 8 / 7 |
| 77 | P031 | [lucab85/labfork](https://github.com/lucab85/labfork) | 7.44 | 8 / 7 / 8 | 8 / 7 / 8 | 7 / 7 / 7 |
| 77 | P129 | [mevlanayalcin/vx-branch](https://github.com/mevlanayalcin/vx-branch) | 7.44 | 8 / 7 / 7 | 8 / 8 / 7 | 8 / 8 / 6 |
| 77 | P120 | [silizabusiness/vise](https://github.com/silizabusiness/vise) † | 7.44 | 7 / 7 / 5 | 8 / 8 / 6 | 9 / 9 / 8 |
| 77 | P045 | [stellarlumens29/branchbox](https://github.com/stellarlumens29/branchbox) | 7.44 | 7 / 6 / 7 | 8 / 8 / 8 | 8 / 8 / 7 |
| 77 | P118 | [Thirumurugan-12/stack-point](https://github.com/Thirumurugan-12/stack-point) | 7.44 | 8 / 7 / 7 | 8 / 8 / 7 | 8 / 8 / 6 |
| 77 | P136 | [Timidan/pgfork](https://github.com/Timidan/pgfork) | 7.44 | 8 / 9 / 7 | 8 / 9 / 5 | 8 / 8 / 5 |
| 89 | P122 | [connex123/Tomograph](https://github.com/connex123/Tomograph) † | 7.33 | 7 / 7 / 7 | 8 / 8 / 8 | 7 / 7 / 7 |
| 89 | P081 | [Makabeez/aftershock](https://github.com/Makabeez/aftershock) | 7.33 | 8 / 8 / 7 | 8 / 8 / 6 | 7 / 8 / 6 |
| 89 | P095 | [Milliebanned/lifeboat](https://github.com/Milliebanned/lifeboat) † | 7.33 | 8 / 8 / 8 | 8 / 8 / 6 | 7 / 7 / 6 |
| 92 | P101 | [koredeve/vx-pack](https://github.com/koredeve/vx-pack) | 7.22 | 8 / 8 / 6 | 8 / 8 / 5 | 8 / 8 / 6 |
| 92 | P052 | [Lambersonistaken/snapreacher](https://github.com/Lambersonistaken/snapreacher) | 7.22 | 8 / 7 / 7 | 8 / 7 / 7 | 8 / 7 / 6 |
| 92 | P041 | [tinotendamaisiri/parly](https://github.com/tinotendamaisiri/parly) | 7.22 | 8 / 7 / 7 | 8 / 8 / 6 | 7 / 8 / 6 |
| 92 | P103 | [YangMakes/Locklane](https://github.com/YangMakes/Locklane) | 7.22 | 8 / 7 / 7 | 8 / 7 / 6 | 8 / 8 / 6 |
| 96 | P110 | [AshunFeiyu/virtax-pulse](https://github.com/AshunFeiyu/virtax-pulse) † | 7.11 | 8 / 7 / 6 | 8 / 7 / 6 | 8 / 8 / 6 |
| 96 | P147 | [iulio/vxgpu](https://github.com/iulio/vxgpu) † | 7.11 | 7 / 9 / 4 | 8 / 10 / 5 | 7 / 9 / 5 |
| 96 | P008 | [windgksh/AutomataWorkersPublic](https://github.com/windgksh/AutomataWorkersPublic) | 7.11 | 7 / 6 / 7 | 8 / 7 / 7 | 8 / 7 / 7 |
| 99 | P142 | [Timioni001/NIVRA](https://github.com/Timioni001/NIVRA) | 7.00 | 7 / 6 / 6 | 8 / 7 / 7 | 8 / 7 / 7 |
| 100 | P061 | [munirlv1/terraform-provider-virtax](https://github.com/munirlv1/terraform-provider-virtax) | 6.89 | 7 / 6 / 8 | 7 / 6 / 7 | 7 / 7 / 7 |
| 100 | P076 | [senzybiggy/forklab-virtax](https://github.com/senzybiggy/forklab-virtax) | 6.89 | 7 / 5 / 6 | 8 / 6 / 7 | 8 / 8 / 7 |
| 100 | P050 | [shellhaki/classfork](https://github.com/shellhaki/classfork) † | 6.89 | 8 / 6 / 7 | 8 / 6 / 7 | 7 / 6 / 7 |
| 100 | P084 | [UEddy/scry](https://github.com/UEddy/scry) † | 6.89 | 8 / 8 / 7 | 7 / 9 / 4 | 6 / 8 / 5 |
| 100 | P025 | [whp-wessel/shade](https://github.com/whp-wessel/shade) † | 6.89 | 7 / 7 / 5 | 8 / 8 / 6 | 7 / 9 / 5 |
| 105 | P016 | [gyubinh001/branchbox](https://github.com/gyubinh001/branchbox) | 6.78 | 7 / 6 / 7 | 7 / 6 / 6 | 8 / 7 / 7 |
| 105 | P100 | [kittenlabsxrm-web/virtax-pulse](https://github.com/kittenlabsxrm-web/virtax-pulse) | 6.78 | 8 / 6 / 6 | 8 / 7 / 6 | 7 / 7 / 6 |
| 105 | P072 | [victorjayeoba/unrun](https://github.com/victorjayeoba/unrun) | 6.78 | 8 / 7 / 6 | 8 / 6 / 7 | 7 / 7 / 5 |
| 108 | P053 | [Cubiczan/cubiczan-virtax-sandbox](https://github.com/Cubiczan/cubiczan-virtax-sandbox) | 6.67 | 7 / 6 / 6 | 7 / 6 / 6 | 8 / 7 / 7 |
| 108 | P106 | [r0ebn/counterpoint](https://github.com/r0ebn/counterpoint) | 6.67 | 7 / 6 / 6 | 8 / 7 / 6 | 7 / 7 / 6 |
| 108 | P035 | [SCDO-MEL/virtax-meter](https://github.com/SCDO-MEL/virtax-meter) | 6.67 | 8 / 7 / 6 | 8 / 8 / 5 | 6 / 8 / 4 |
| 108 | P066 | [zalana28/shortest-failure](https://github.com/zalana28/shortest-failure) | 6.67 | 7 / 6 / 7 | 7 / 6 / 7 | 7 / 7 / 6 |
| 112 | P062 | [aliiqbal24/pennyglass](https://github.com/aliiqbal24/pennyglass) | 6.56 | 7 / 6 / 7 | 7 / 6 / 6 | 7 / 7 / 6 |
| 112 | P056 | [dc-infosec/receipt-drill](https://github.com/dc-infosec/receipt-drill) | 6.56 | 7 / 6 / 7 | 7 / 6 / 6 | 7 / 7 / 6 |
| 112 | P044 | [ibnweb3/pickup](https://github.com/ibnweb3/pickup) | 6.56 | 8 / 7 / 7 | 7 / 6 / 6 | 6 / 6 / 6 |
| 112 | P060 | [ledondev520/ForkProof](https://github.com/ledondev520/ForkProof) | 6.56 | 7 / 5 / 6 | 7 / 6 / 7 | 7 / 7 / 7 |
| 116 | P097 | [CryptoZephyr/viltrum](https://github.com/CryptoZephyr/viltrum) | 6.44 | 7 / 6 / 6 | 7 / 6 / 6 | 7 / 7 / 6 |
| 116 | P085 | [Dewforest/virtax-fieldkit](https://github.com/Dewforest/virtax-fieldkit) | 6.44 | 6 / 5 / 7 | 7 / 6 / 7 | 7 / 7 / 6 |
| 118 | P004 | [khsbory/rewind-virtax](https://github.com/khsbory/rewind-virtax) | 6.33 | 7 / 6 / 6 | 7 / 6 / 5 | 7 / 7 / 6 |
| 119 | P055 | [boothlord/forkline](https://github.com/boothlord/forkline) † | 6.22 | 7 / 6 / 6 | 7 / 6 / 6 | 6 / 7 / 5 |
| 119 | P119 | [efimov-agent/virtax-dotnet](https://github.com/efimov-agent/virtax-dotnet) | 6.22 | 6 / 5 / 7 | 7 / 6 / 7 | 6 / 6 / 6 |
| 121 | P054 | [Eren-dotcom/forkdiff-virtax](https://github.com/Eren-dotcom/forkdiff-virtax) | 6.11 | 6 / 5 / 6 | 7 / 5 / 6 | 7 / 7 / 6 |
| 121 | P014 | [SCDO-MEL/virtax-pool](https://github.com/SCDO-MEL/virtax-pool) | 6.11 | 6 / 5 / 6 | 7 / 5 / 6 | 7 / 7 / 6 |
| 123 | P063 | [backburner036-prog/virtax-go](https://github.com/backburner036-prog/virtax-go) | 6.00 | 6 / 5 / 6 | 7 / 6 / 6 | 6 / 6 / 6 |
| 123 | P037 | [lumuti118/virtax-probe](https://github.com/lumuti118/virtax-probe) | 6.00 | 6 / 5 / 7 | 7 / 5 / 6 | 6 / 6 / 6 |
| 125 | P046 | [Ghost-Quantum/checkpoint-agent](https://github.com/Ghost-Quantum/checkpoint-agent) | 5.89 | 6 / 5 / 6 | 7 / 5 / 5 | 7 / 6 / 6 |
| 125 | P126 | [ParanormalRave/dryfork](https://github.com/ParanormalRave/dryfork) | 5.89 | 7 / 6 / 5 | 7 / 6 / 4 | 6 / 8 / 4 |
| 127 | P090 | [dhruvawani17/vitax](https://github.com/dhruvawani17/vitax) | 5.78 | 6 / 5 / 5 | 7 / 5 / 5 | 6 / 7 / 6 |
| 127 | P091 | [sajadxdp0/branchdb](https://github.com/sajadxdp0/branchdb) | 5.78 | 7 / 6 / 5 | 7 / 5 / 5 | 6 / 7 / 4 |
| 127 | P005 | [zuhalsicim/virtax-pointtree](https://github.com/zuhalsicim/virtax-pointtree) | 5.78 | 7 / 6 / 4 | 7 / 6 / 4 | 6 / 8 / 4 |
| 130 | P099 | [80058-JASON/runner-kvm-probe](https://github.com/80058-JASON/runner-kvm-probe) | 5.56 | 6 / 5 / 5 | 7 / 5 / 5 | 6 / 6 / 5 |
| 130 | P131 | [abstradeapi/Stackfork](https://github.com/abstradeapi/Stackfork) | 5.56 | 7 / 6 / 5 | 4 / 6 / 4 | 6 / 8 / 4 |
| 132 | P114 | [Emmo00/vessi](https://github.com/Emmo00/vessi) † | 5.44 | 7 / 7 / 3 | 5 / 8 / 3 | 5 / 8 / 3 |
| 133 | P007 | [wezn/virtax-gpu](https://github.com/wezn/virtax-gpu) † | 5.33 | 8 / 9 / 5 | 2 / 5 / 1 | 6 / 8 / 4 |
| 134 | P073 | [agungvg/forkrace-virtax](https://github.com/agungvg/forkrace-virtax) | 5.22 | 6 / 5 / 5 | 6 / 5 / 5 | 5 / 6 / 4 |
| 135 | P092 | [MatrixTechTeam/Rehearsal](https://github.com/MatrixTechTeam/Rehearsal) | 5.11 | 7 / 6 / 5 | 4 / 5 / 4 | 5 / 7 / 3 |
| 136 | P087 | [aniketgrimdall-cell/arcboot](https://github.com/aniketgrimdall-cell/arcboot) | 5.00 | 5 / 5 / 6 | 6 / 4 / 5 | 5 / 5 / 4 |
| 136 | P049 | [cs23b1055-eng/vscale](https://github.com/cs23b1055-eng/vscale) | 5.00 | 6 / 6 / 5 | 3 / 5 / 4 | 5 / 7 / 4 |
| 136 | P019 | [zfamsz/forkbox](https://github.com/zfamsz/forkbox) † | 5.00 | 6 / 4 / 5 | 6 / 4 / 4 | 6 / 6 / 4 |
| 139 | P132 | [Icecubesaad/branchdb-merge-lab](https://github.com/Icecubesaad/branchdb-merge-lab) † | 4.89 | 6 / 5 / 5 | 4 / 4 / 5 | 5 / 6 / 4 |
| 139 | P009 | [Imperiabughunter/phantom](https://github.com/Imperiabughunter/phantom) † | 4.89 | 5 / 5 / 4 | 5 / 6 / 4 | 5 / 6 / 4 |
| 141 | P137 | [mohammad-modares/virtax-miniapp-scan](https://github.com/mohammad-modares/virtax-miniapp-scan) | 4.67 | 5 / 4 / 4 | 6 / 4 / 4 | 5 / 6 / 4 |
| 142 | P036 | [hibi89/virtax-holiday-hackathon-2026-2027](https://github.com/hibi89/virtax-holiday-hackathon-2026-2027) | 4.56 | 5 / 4 / 5 | 5 / 4 / 3 | 5 / 6 / 4 |
| 143 | P104 | [revan997/virtax-python-sdk](https://github.com/revan997/virtax-python-sdk) | 4.44 | 5 / 4 / 4 | 4 / 4 / 4 | 5 / 6 / 4 |
| 144 | P001 | [herdin72/vxpool](https://github.com/herdin72/vxpool) | 4.33 | 5 / 4 / 4 | 3 / 4 / 4 | 5 / 6 / 4 |
| 145 | P089 | [0x65dead/forkyard](https://github.com/0x65dead/forkyard) † | 3.89 | 5 / 5 / 3 | 2 / 4 / 3 | 4 / 6 / 3 |
| 145 | P145 | [usmanbalouch2762/cockroach-virtax-sandbox](https://github.com/usmanbalouch2762/cockroach-virtax-sandbox) | 3.89 | 5 / 4 / 3 | 3 / 4 / 3 | 4 / 6 / 3 |
| 147 | P065 | [jin0502/virtax-canonical-boundary](https://github.com/jin0502/virtax-canonical-boundary) | 3.33 | 4 / 3 / 3 | 2 / 2 / 2 | 5 / 6 / 3 |

## Review method


Searched GitHub repositories for [virtax](https://github.com/search?q=virtax&type=repositories), [recent README matches](https://github.com/search?q=virtax+in%3Areadme+pushed%3A%3E%3D2026-12-20&type=repositories), [recent forks](https://github.com/search?q=virtax+fork%3Aonly+pushed%3A%3E%3D2026-12-21&type=repositories), and [recent commits](https://github.com/search?q=virtax+committer-date%3A%3E%3D2026-12-21&type=commits). The first two returned 137 and 173 hits with overlap. The working set after deduplication and filtering on recent updates was 164. Removed 20 infrastructure, unrelated, plan-only, empty, probe or duplicate repos and added two source forks (Keyring and Outlive) and one commit match (Scry). Scry has a weak link because its README did not name virtax. Some lab tools were retained when they had a distinct usable deliverable. Straddle includes its separate source repo. The two Tributaries have different owners and descriptions. Related repos without enough material include [Brink](https://github.com/ericxu1070/brink) with no root README at review time and [point-cleaner](https://github.com/web3charlee/point-cleaner) with only a title in the README.

### How to read the numbers

Every reviewer scored every public candidate independently, in a different order. Anonymous screening IDs start with P. Top 20 plus ties advanced to 21 places with new IDs starting with F. Final order uses only that round. Treat the other 126 as the remaining screen ranks. Equal totals share a rank. Average the nine marks per entry, three judges times three criteria, before rounding. No official numeric weights are public. The initial screen used integer scores. The finalist review allowed half points. Never compare the absolute scores across rounds as if the inputs were identical.

The organizer's three engineering criteria were used. No stars, ownership, video polish, existing reviews, personal notes or local changes were supplied. Codex prepared packets and aggregated results, with no vote. Claude Code used safe mode, disabled auto-memory, no tools and no persistent session. Antigravity used its default model for round one and Gemini Helium Medium for rounds two and three. OpenCode used DeepSeek V4.1 Flash Free with tool permissions denied. Standalone Gemini CLI rejected this account type. Each CLI ran from a temporary folder outside the project and was instructed to use only the supplied data. Names, handles and links were filtered where possible. Identifying terminology can survive, and model memories cannot be independently audited. The initial Claude pilot on 145 was discarded after fork discovery. No previous scores were supplied to the new sessions.

The source material was the public GitHub description, selected README text and file-path counts. The short screen used up to 370 characters of overview, 245 of results and 105 of limitations. The final used up to 1,400, 1,100 and 480 respectively plus some filenames. Heuristic clipping can omit results or pick irrelevant lines. Public Actions were spot-checked separately. No competitor binaries were run, and claims remain author-reported. Reviewers can misread abbreviated evidence. The numbers illustrate how much results can change with the evidence supplied.


[Official criteria](https://virtax.dev/hackathon/) · [Codex cloud handoff](CODEX-HANDOFF.md)

## Focused reviewer comments

The following comments are model output. Check claims against the actual evidence. In particular the guest survives while the killed monitor is replaced.

### Nine Lives

- **Claude** Changes the Virtax monitor itself so machines survive its death or upgrade, reusing its own `prepare` and `restore`; very hard systems work (shared-memory keeper, crash-consistent journal, in-flight writes); 4,000/4,000 survivals across four kill modes, a stock comparison, 26 targeted death points, CI, disclosed failures and four faults fixed upstream; limits are the 39-file patch pinned to one release, simultaneous monitor and keeper death still being fatal, and nested-KVM-only timings; `./try` is simple but needs an empty Ubuntu 26.04 x86-64 KVM server, though the replay needs no setup; the supplied README cuts off before its full limits section.
- **Antigravity** Patches virtax-vmm (+4.1k lines) for crash/SIGKILL survival and live upgrades, reusing prepare/restore and finding 4 confirmed upstream bugs; deep CLONE_VM keeper, lock/alloc-free recovery, atomic MMIO journal, and crash-loop skipping; strong controls (stock 0/1, both-killed 0/1), 4x1,000 kills, 26 injection points, upgrade/rollback tests, and honest tail/nested-KVM caveats (minor gap: unmeasured spawn tail); high operator value; `./try` needs Ubuntu 26.04 x86-64 KVM + root.
- **OpenCode** Deep VMM-level crash survival for running machines using a shared-memory keeper, device-write journal, and in-place restore; exceptional systems difficulty with large kill/disk/TCP evidence and upstream bug reports, though intrusive and tied to x86-64 KVM Virtax.

### LabFork

- **Claude** Strong use of Virtax capture, fork and network isolation for resettable multi-node labs, with replacements proved healthy before the swap; difficulty is mostly orchestration on top of existing primitives; excellent controls (positive-control isolation probes, journal, fault injection, 71/71 checks, raw data) and candid limits (nested KVM only, shared CA and token, one-run timings for some distributions); running it needs a Virtax cluster, a KVM host and about 9 GiB of free memory.
- **Antigravity** Uses unmodified Virtax via SDK to capture/fork/blue-green-reset multi-node K3s/kubeadm/k0s/MicroShift labs with isolated networks and an intent journal; solid orchestration and latency profiling (36.7s build vs 3.5s fork) with honest non-atomic/non-hostile/nested-KVM caveats and positive isolation controls, but evidence covers 0.1.20–0.1.22 while pinning 0.1.25 and has n=1 baseline and extra-distro runs; practical for K8s training; easy `uv` + API key setup with `doctor`/`cleanup`.
- **OpenCode** Solid multi-node K8s lab lifecycle built on Virtax snapshots/forks, with isolation checks, failure-injected integration tests, benchmarks, and candid limits; mostly orchestration rather than platform internals, and judge setup needs an existing Virtax/KVM cluster.

## Finalist comments
Technical comments below are unverified model interpretations, with their original wording. V / D / B refer to virtax integration, difficulty and engineering quality.

### 1. [LSUDOKO/nine-lives](https://github.com/LSUDOKO/nine-lives) · 9.22

- **Claude** 9 9.5 9.5 | Machine survives monitor death; thousands of randomized kills including keeper; adds client delay, new-KVM page-table cost.
- **Antigravity** 9.5 9.5 9 | Monitor survives kill -9 and upgrades with 4k/4k trials and 4 virtax fixes; page-table refill unmeasured.
- **OpenCode** 9 9 9 | Keeper restores killed monitor, preserving memory and TCP; live upgrades work, but client stalls reach hundreds of milliseconds.

### 2. [StephenSook/as-you-were](https://github.com/StephenSook/as-you-were) · 9.11

- **Claude** 9 10 9 | Machines survive host kernel panic via standby kernel; 100/100 ordered panics, but small machines, one rented server.
- **Antigravity** 9 9.5 8.5 | Hot-standby Linux in RAM survives host panic keeping TCP; strong 100-run evidence, 7 undecided, single host.
- **OpenCode** 9 9.5 8.5 | Standby Linux survives hypervisor panic preserving memory and connections; durability count leaves seven undecided on unreleased build.

### 3. [fexx301/tributary](https://github.com/fexx301/tributary) · 8.89

- **Claude** 8 9.5 9 | Merges divergent process memory across servers; adversarial tests; refuses unsafe loops, though some conflict misses remain.
- **Antigravity** 8.5 9 8.5 | Cross-server fork and memory/disk merge with 4 virtax bugs found; strong fuzzing, but restricted loop classes.
- **OpenCode** 9.5 9.5 8.5 | Distributed fork and memory/file merge accelerate parallel work with strong tests; undetectable write skew forces conservative refusal.

### 3. [SaltyTaro/headstart](https://github.com/SaltyTaro/headstart) · 8.89

- **Claude** 9 9 8.5 | Kernel-module post-copy wake without userfaultfd; large measured gains and failure drills; temporary storage-server dependency.
- **Antigravity** 9 9 8 | Kernel-module demand-paged wake cuts 13s to 0.36s across x86/arm64; dual-dependency window, excerpt lacks failure counts.
- **OpenCode** 9 9.5 9 | Kernel demand paging starts VMs before memory arrives, with x86/arm64 cloud gains; machines depend on storage until complete.

### 5. [JahanzaibMohsin9/ramify](https://github.com/JahanzaibMohsin9/ramify) · 8.83

- **Claude** 9 9 9 | Consistent cluster forks and fault-tree search found three fixed bugs; probabilistic replay, small clusters.
- **Antigravity** 9 8.5 8.5 | Cluster-consistent fork tree finds 3 fixed bugs plus etcd/Postgres; non-deterministic replays give CIs, not certainty.
- **OpenCode** 9 9 8.5 | Cluster-wide consistent forks preserve inter-VM connections and expose real upstream bugs; few scenarios and x86-only limits breadth.

### 5. [rmonsur/straddle](https://github.com/rmonsur/straddle) · 8.83

- **Claude** 9 9.5 8 | Post-copy migration plus a guest spanning two servers; page-checked moves; either server's loss is fatal mid-move.
- **Antigravity** 9 9.5 7.5 | Deep virtax post-copy migration plus split-host guest; strong checks, though split-host evidence thin and dual-host risk.
- **OpenCode** 9 9.5 8.5 | Post-copy migration survives writes above network speed and splits CPUs across hosts; losing either server meanwhile is fatal.

### 7. [duongnq2798/later](https://github.com/duongnq2798/later) · 8.78

- **Claude** 8.5 9 9 | Skips idle guest time to expose long-horizon bugs; 1,338 planted faults noticed; only idle time skipped.
- **Antigravity** 8.5 8.5 8.5 | Forks VMs weeks ahead to catch real HAProxy/Node 2^31ms bugs; one-way time skip, late-timer caveats.
- **OpenCode** 9 9.5 8.5 | Fast-forwards cloned VM clocks to expose latent failures; works only on copies and needs service-specific health checks.

### 7. [Marc-Dvci/cup-of-sugar](https://github.com/Marc-Dvci/cup-of-sugar) · 8.78

- **Claude** 9 10 8 | Borrows remote processors live and survives lender reset; guarded overhead notable, evidence covers few configurations.
- **Antigravity** 9 9.5 7.5 | Cross-server borrowed vCPUs with guarded reset recovery in virtax patches; thin stats, missing Ubuntu kernel feature.
- **OpenCode** 9 9.5 7.5 | Remote vCPUs span servers and survive lender reset; resumes from last settlement, ~1s pause, requiring kernel patches.

### 9. [iamrobertmoore/virtax-rewind](https://github.com/iamrobertmoore/virtax-rewind) · 8.72

- **Claude** 8.5 8.5 9 | In-place millisecond rewind; 27,562 clean soak rewinds; 1 GiB disk limit, advantage narrows against release.
- **Antigravity** 9 8.5 8.5 | First-class in-place microVM rewind in 6.5ms with 27k soak; 1 GiB disk cap, limits excerpt empty.
- **OpenCode** 9 9 8.5 | In-place VMM rewind restores memory, disks and devices in milliseconds, soak-tested; disk undo capped at 1 GiB.

### 10. [Sacura1/samewire](https://github.com/Sacura1/samewire) · 8.67

- **Claude** 9 9 8.5 | eBPF LAN semantics, TCP-preserving standbys and network forks; throughput cost, small-scale tests.
- **Antigravity** 8.5 8.5 8 | eBPF LAN emulation, hot standby, and network forks beside virtax; notable single-host standby throughput overhead.
- **OpenCode** 9 9 8.5 | Broadcast/multicast, movable addresses and TCP-preserving standby on Virtax; pause reaches seconds and standby costs throughput.

### 11. [iftikar0016/ferry](https://github.com/iftikar0016/ferry) · 8.61

- **Claude** 9 9 8.5 | Live cross-cluster, cross-vendor and browser-tab moves; broad fault trials; Intel/AMD needs prior restart.
- **Antigravity** 8 8.5 7 | Live VM export to browser tab and cross-vendor moves; thin metrics excerpt and unexplained older crashes.
- **OpenCode** 9.5 9.5 8.5 | Exports live VMs to browser or cluster with connections intact; some crashes unexplained, cross-vendor CPUs require restart.

### 12. [nikolas-sapa/virtax-hackathon](https://github.com/nikolas-sapa/virtax-hackathon) · 8.56

- **Claude** 8.5 8.5 8.5 | Causal selective rollback across machines with crash-model checks; configured gateway routes only, sent actions irreversible.
- **Antigravity** 8 8.5 8.5 | Causal speculative rollback across agent VMs with 100k model checks; cannot retract allowed outbound calls.
- **OpenCode** 8.5 9.5 8.5 | Selective VM rollback undoes causal side effects with model-checked crash tests; irreversible external actions remain outside guarantees.

### 13. [edycutjong/earlyriser](https://github.com/edycutjong/earlyriser) · 8.50

- **Claude** 8.5 8.5 8 | Post-copy wake patches across three layers with planted-bug checker; single slow disk, full-load gain small.
- **Antigravity** 8.5 8.5 7.5 | Lazy wake across 17 patches with record replay and planted-bug checks; slow-disk gain, limits excerpt stubbed.
- **OpenCode** 9 9.5 8.5 | Demand-pages hibernated VMs to answer sooner; full memory still arrives at old speed and gains depend on disk.

### 14. [Manuel-dev01/vxlet](https://github.com/Manuel-dev01/vxlet) · 8.44

- **Claude** 9 8 8.5 | Kubernetes pods as machines with fork scaling and live migration; slow first request, fork-safety blind spots.
- **Antigravity** 8.5 7.5 8 | K8s virtual-kubelet with fork-scaling and live pod moves; good metrics, slow first request, undetectable hostname state.
- **OpenCode** 9 9 8.5 | Kubernetes pods run as Virtax VMs with fork scaling and live migration; few scaling runs, incomplete fork checks.

### 15. [itssaharsh/whodunit](https://github.com/itssaharsh/whodunit) · 8.39

- **Claude** 7.5 9 8 | Snapshot and packet replay finds the writing code line; counter-checks and "not proven"; C/C++ servers only.
- **Antigravity** 8 8.5 8 | Continuous snapshots plus packet-replay blame beats rr throughput with strong controls; C/C++ only, determinism caveats.
- **OpenCode** 8.5 9.5 8.5 | Record/replay localizes the second and source line with negative controls; limited to C/C++ workloads, with ambiguous intervals.

### 15. [Pavilion-devs/touchdown](https://github.com/Pavilion-devs/touchdown) · 8.39

- **Claude** 8 8 9 | Live server migration with rehearsal copies; 226 landings, no lost orders; five kill failures, later fixed.
- **Antigravity** 8 7.5 8 | Rehearsed live server-to-virtax migration with 7M orders and 217/222 kills; 5-6s cutover pause, limits excerpt empty.
- **OpenCode** 9 9 9 | Live-cutover migration with rehearsal and fencing preserves millions of orders; five early kill runs failed, later fixed.

### 17. [Oluwatimothy/hotfix](https://github.com/Oluwatimothy/hotfix) · 8.28

- **Claude** 8 9 7.5 | Cluster-wide live kernel patching with fork rehearsal; 865 functions replaced; x86 only, one cluster tested.
- **Antigravity** 8 8.5 7.5 | Live guest kernel patching with fork rehearsal (1.3ms pause, 865 functions); x86-only, one cluster, young scope.
- **OpenCode** 9 9 8 | Live kernel swapping patches fleets without restarts; only one cluster, two kernels and x86 tested, forging costs throughput.

### 18. [mryavascann/aftersync](https://github.com/mryavascann/aftersync) · 8.22

- **Claude** 8.5 8.5 8.5 | Output commit until pool durability on unmodified virtax; strong loss control; substantial latency with distant pools.
- **Antigravity** 8 8 8 | Holds network egress until pool persists writes (0/15.5k vs 40k lost); pool-RTT latency and dual-cut caveat.
- **OpenCode** 8 8 8.5 | Withholds replies until storage pool persists writes, preventing loss on server death; latency rises; power-cut copy divergence remains.

### 19. [shiran-yu/virtax-sentry](https://github.com/shiran-yu/virtax-sentry) · 8.17

- **Claude** 7.5 7.5 8 | Fork-shared eBPF egress budgets and hostnames; versioned public tests; single node, inheritance partly superseded upstream.
- **Antigravity** 8.5 8 8.5 | eBPF hostname and byte-budget across forks found virtax leak 2201; single node, routed/EVPN and peer-VM gaps.
- **OpenCode** 8.5 8.5 8.5 | eBPF hostname egress and fork-shared byte budgets hold across releases; one-node scope and brittle fork-parent attribution remain.

### 20. [VladimirRadev/understudy](https://github.com/VladimirRadev/understudy) · 8.11

- **Claude** 9 9 8 | Whole-server failover preserving memory and TCP; honest measurements, but roughly 300–480 ms per answer.
- **Antigravity** 8 7.5 7 | Unmodified-virtax synchronous checkpoint failover fixes pool leak 1936; 320-480ms latency and pool exhaustion limit use.
- **OpenCode** 8.5 8.5 7.5 | Replicates live memory and connections across server loss, but adds hundreds of milliseconds and exhausts snapshot pool capacity.

### 21. [softalpha0/Forklore](https://github.com/softalpha0/Forklore) · 7.83

- **Claude** 8 7.5 8.5 | Fork-aware exactly-once logs, 375 kills without loss; single server, relies on undocumented generation-id location.
- **Antigravity** 7.5 7 7.5 | Deduplicated fork/rollback log collector with strong kill tests; single server only, undocumented fixed memory offset.
- **OpenCode** 8 8.5 8 | Deduplicates and orders logs across cloned or rolled-back VMs; single-server validation and undocumented memory identity make it fragile.

## Outside the main screen

- [boxd-sh/virtax](https://github.com/boxd-sh/virtax)
- [brianobot/hackmasters-virtax](https://github.com/brianobot/hackmasters-virtax)
- [mdsraihaniqbal1999/virtax-hostmeter](https://github.com/mdsraihaniqbal1999/virtax-hostmeter)
- [dr4ken-soul/virtax-runner-test](https://github.com/dr4ken-soul/virtax-runner-test)
- [rmonsur/virtax-straddle](https://github.com/rmonsur/virtax-straddle)
- [Ramy888/virtax-lab](https://github.com/Ramy888/virtax-lab)
- [mikeseun/virtax-blueprint](https://github.com/mikeseun/virtax-blueprint)
- [raj921/virtax-ci-test](https://github.com/raj921/virtax-ci-test)
- [Zeddli/control-plane-plugins-for-virtax](https://github.com/Zeddli/control-plane-plugins-for-virtax)
- [StephenSook/virtax-smoke-test](https://github.com/StephenSook/virtax-smoke-test)
- [boxd-sh/terraform-provider-virtaxinstall](https://github.com/boxd-sh/terraform-provider-virtaxinstall)
- [lalangweb3/virtax-actions-probe](https://github.com/lalangweb3/virtax-actions-probe)
- [nifoche/virtax-holiday-hackathon-2026](https://github.com/nifoche/virtax-holiday-hackathon-2026)
- [Viswesh934/vesper](https://github.com/Viswesh934/vesper)
- [arjan/awesome-agent-sandboxes](https://github.com/arjan/awesome-agent-sandboxes)
- [akanjiolayinka/Nodus](https://github.com/akanjiolayinka/Nodus)
- [scraly/developers-conferences-agenda](https://github.com/scraly/developers-conferences-agenda)
- [rust-unofficial/awesome-rust](https://github.com/rust-unofficial/awesome-rust)
- [rebornwwp/lkm-learn](https://github.com/rebornwwp/lkm-learn)
- [amanbolat/awesome-rust-with-stars](https://github.com/amanbolat/awesome-rust-with-stars)
