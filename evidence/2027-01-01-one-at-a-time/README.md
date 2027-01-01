# One new monitor at a time

Two runs on virtax 0.1.30 with [patch 0012](../../patches/0012-Have-one-new-monitor-at-a-time.patch) and the kernel module, each on nine servers of GitHub's, and each server with its own seed for the instants of the kills.

Each round kills the monitor, and then once or twice the keeper that is at its work at that moment, with an even chance of the new monitor that it has started. This is the target that [failed twice](../2027-01-01-torn-timeout) before the patch.

| | [Run 53131259831](https://github.com/LSUDOKO/nine-lives/actions/runs/53131259831), seeds 9 to 17 | [Run 53134151147](https://github.com/LSUDOKO/nine-lives/actions/runs/53134151147), seeds 20 to 28 |
| --- | --- | --- |
| Rounds | 3,400: eight runs of 300 and one of 1,000 | 9,000: nine runs of 1,000 |
| Survived | 3,400 | 9,000 |
| Rounds that met a keeper at its work | 3,400 | 9,000 |
| Two monitors with the machine at once, by the storage server's log | none | none |
| Standstill, median | 25.7 ms | 27.7 ms |
| Standstill, 99 of 100 within | 80.0 ms | 84.8 ms |
| Standstill, longest | 238.3 ms | 215.6 ms |
| Standstills over 100 ms | 13 | 37 |
| Longest answer that the client waited for | 245.4 ms | 229.3 ms |
| TCP connection, boot, count in memory | the same in all nine | the same in all nine |
| Disk blocks written | 1,200,584 | 3,088,127 |
| Disk blocks read back wrong | none | none |

In each run one written block was not read back before the run ended. Before the patch, 1,000 rounds had two monitors at once four times.

The first run is of commit [dfd9ddf](https://github.com/LSUDOKO/nine-lives/tree/dfd9ddf). After it the patch was given one thing more: if a new monitor cannot be started at all, the number of its descriptor is forgotten. The second run has that, and its records also say whom each round killed: 13,239 keepers and 4,093 new monitors beside the 9,000 monitors. A run between the two was stopped within minutes, to give it that, and kept no record.

Each `seed-N.json.gz` is the whole record of one server: `zcat seed-17.json.gz | jq .checks`.

## What this does not show

One of the two failures was never seen again, so its cause is an inference. In the [shorter run](../2027-01-01-torn-timeout/#the-shorter-test-also-failed-on-a-second-run) a keeper said nothing for 10 s after its monitor was killed, and the storage server saw no two monitors there. It happened once, so 12,400 rounds without it do not prove it gone. [What it most likely waited for](../2027-01-01-torn-timeout/#the-likely-cause-the-logs-lock) is the log of the dead monitor. These rounds ran on earlier forms of patch 0012, which left out one line of that log. The patch as it is now leaves out all of them, and is otherwise the same as in the second run. If it comes again, `prove/kills` writes down what each thread of the keeper and the monitor waits on, and whether the machine comes back later.

## What these rounds showed later

`failed` in a record counts the new monitors that were tried in vain. There are 33 in the 12,400 rounds, and in 19 of them the proof had killed no new monitor. Mostly the next try had the machine some milliseconds later, so nothing failed and I did not see it. Then [run 53136408917](https://github.com/LSUDOKO/nine-lives/actions/runs/53136408917) had one that took 2,026 ms, which is round 286 of [`closed-number.json.gz`](closed-number.json.gz).

The fault was in patch 0012 itself. As a keeper starts a new monitor, the kernel writes the number of a descriptor for it into the keeper's memory. If the keeper is killed inside that call, the kernel takes the number back, and what it wrote stays. The next keeper opens the file with the machine's state, which gets that number, as it is the lowest that is free. Then it closed what the number of the monitor before named, and that was this file. Its new monitor found no state and ended, and once it took two seconds to do so.

The patch closes nothing there any more, and its test holds an open file under such a number.
