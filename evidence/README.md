# What the runs showed

Every file is as `prove/` wrote it on a GitHub runner. Runs that found a fault are kept too.

The standstills of every row before `clock` are counted from when the kernel said that the monitor
was gone. With a vhost that is some milliseconds after the kill, 4 on average, and the machine stood
still in those as well. From `clock` on they are counted from the kill, and each kill also has the
time that the other machine waited for its answer (`waited_ms`).

| Folder | Run | What it showed |
| --- | --- | --- |
| `2026-12-27-first` | [52012166574](https://github.com/LSUDOKO/nine-lives/actions/runs/52012166574) | virtax's own monitor killed once: the machine ended. Nine Lives killed 100 times: nothing lost, half of the kills within 45.3 ms. |
| `2026-12-27-second` | [52013053551](https://github.com/LSUDOKO/nine-lives/actions/runs/52013053551) | 100 monitors, and 100 of monitors, keepers and new monitors: nothing lost. But 38 descriptors were left to each next life, and the assets were hashed while the machine stood still: half within 66.9 ms. |
| `2026-12-27-third` | [52014449929](https://github.com/LSUDOKO/nine-lives/actions/runs/52014449929) | Both mended: half within 11.3 ms. Three kills of a hundred took five seconds, for the takeover was now fast enough to meet a race in virtax's storage server ([docs/found.md](../docs/found.md)). Seven machines went on under a new build, and under the old one when the new one was broken. |
| `2026-12-27-fourth` | [52016159014](https://github.com/LSUDOKO/nine-lives/actions/runs/52016159014) | The race is waited out: 200 of 200 survived, half within 12.4 ms (monitors) and 13.0 ms (mixed), the longest 144 ms. |
| `2026-12-27-fifth` | [52018697498](https://github.com/LSUDOKO/nine-lives/actions/runs/52018697498) | 100 of 100 monitors, but the mixed run lost its machine at kill 43, to an NMI that KVM would not take back ([docs/found.md](../docs/found.md)). One shape failed for the proof's own sake: the guest's `/dev/shm` was too small for what it was to hold. |
| `2026-12-27-sixth` | [52021989330](https://github.com/LSUDOKO/nine-lives/actions/runs/52021989330) | 300 of 300 with the NMI mended, 100 of them killed within 3 ms of having the machine. Two shapes failed: a part of the machine had gone silent while processors and disks came and went. |
| `2026-12-27-seventh` | [52023350846](https://github.com/LSUDOKO/nine-lives/actions/runs/52023350846) | Everything passed. That was luck for the shapes: the same build failed one of three more tries beside it, which is in the next row. |
| `2026-12-27-young` | [52023353313](https://github.com/LSUDOKO/nine-lives/actions/runs/52023353313) | Six Intel hosts, 150 kills on each, every one within 3 ms of the monitor's having the machine: 900 of 900 survived, half within 10.7 to 16.9 ms, the longest 47.7 ms. KVM said an NMI as an exception 19 times. `shapes-failed.json` is the try whose machine fell silent. |
| `2026-12-27-eighth` | [52025064753](https://github.com/LSUDOKO/nine-lives/actions/runs/52025064753) | Everything passed: 300 of 300 kills and all 15 shapes. And virtax's own monitor, which nobody killed, gave no answer over its net for 15 seconds after the 24th resize ([docs/found.md](../docs/found.md)). |
| `2026-12-27-shrink` | [52025111203](https://github.com/LSUDOKO/nine-lives/actions/runs/52025111203) | The shapes four more times: all passed. Three more tries of 150 resizes on each monitor: nothing fell silent on either. |
| `2026-12-27-thousand` | [52026294354](https://github.com/LSUDOKO/nine-lives/actions/runs/52026294354) | 1,000 monitors, 1,000 of monitors, keepers and new monitors, and 1,000 monitors within 3 ms of having the machine: 3,000 of 3,000 survived, on three machines. Nothing lost, the longest standstill 172.3 ms. Everything else passed too. But the asking machine had stopped after a time worked out beforehand, so the last 136 kills went by with nobody checking the answers, the count and the disk. |
| `2026-12-27-recorded` | [52035443633](https://github.com/LSUDOKO/nine-lives/actions/runs/52035443633) | Five terminal sessions of the final build, as asciicast files: stock killed once, Nine Lives killed twice, `status`, `watch`, and a renewal. `asciinema play` shows them. |
| `all-runs` | the number in each file's name | What nobody kills, from every run that got so far: `cost` on both monitors, 18 times, and `shrink` on each, 13 times. Three more tries of `shrink` are in `2026-12-27-shrink`. |
| `2026-12-27-forgot` | [52032973108](https://github.com/LSUDOKO/nine-lives/actions/runs/52032973108) | The asking machine now goes on to the last kill. The mixed run stopped at kill 604, and `survived` is false there. The machine did live on, with its connection, its count and its disk: its phase is running and the last answer was right. What fell was its count of lives, by 64. A new monitor that was killed right after it had the machine left no list of the deaths before. That is mended. `waited_ms` and `slow` are wrong in this file, by a mistake of the proof with the two clocks. |
| `2026-12-27-clock` | [52034982968](https://github.com/LSUDOKO/nine-lives/actions/runs/52034982968) | That mended, and all of it again: 3,000 of 3,000 survived, and the asking machine noticed each. The lives add up: 1,000 kills end in life 1,001, and 1,000 times two in life 2,001. Half of the standstills are within 16.7 to 19.3 ms, the longest is 394.5 ms. Everything else passed. |

`2026-12-27-clock/console` has what the proofs of that run printed, for GitHub keeps its own logs only for some months.
The unit tests are those of the same build, and `try.txt` is from [run 52039144102](https://github.com/LSUDOKO/nine-lives/actions/runs/52039144102).
`2026-12-27-clock/stages.json` parts each standstill of `nine-monitor.json` into its stages; `docs/media/src/stages.py` made it from the monitors' log.
