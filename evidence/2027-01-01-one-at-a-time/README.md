# One new monitor at a time

[Run 53131259831](https://github.com/LSUDOKO/nine-lives/actions/runs/53131259831), at commit [dfd9ddf](https://github.com/LSUDOKO/nine-lives/tree/dfd9ddf), on virtax 0.1.30 with [patch 0012](../../patches/0012-Have-one-new-monitor-at-a-time.patch) and the kernel module. Nine servers of GitHub's, each with its own seed for the instants of the kills.

Each round kills the monitor, and then once or twice the keeper that is at its work at that moment, with an even chance of the new monitor that it has started. This is the target that [failed twice](../2027-01-01-torn-timeout) before the patch.

| | |
| --- | --- |
| Rounds | 3,400: eight runs of 300 and one of 1,000 |
| Survived | 3,400 |
| Rounds that met a keeper at its work | 3,400 |
| Two monitors with the machine at once, by the storage server's log | none. In 1,000 rounds before the patch, four |
| Standstill | median 25.7 ms, 99 of 100 within 80.0 ms, longest 238.3 ms, 13 over 100 ms |
| Longest answer that the client waited for | 245.4 ms |
| TCP connection, boot, count in memory | the same in all nine runs |
| Disk | 1,200,584 blocks written, all but the last of one run read back, none wrong |

Every check of every run passed. After this run the patch was given one thing more: if a new monitor cannot be started at all, the number of its descriptor is forgotten. Each `seed-N.json.gz` is the whole record of one run: `zcat seed-17.json.gz | jq .checks`.

## What this does not show

One of the two failures was never seen again, so its cause is an inference. In the [shorter run](../2027-01-01-torn-timeout/#the-shorter-test-also-failed-on-a-second-run) a keeper said nothing for 10 s after its monitor was killed, and the storage server saw no two monitors there. It happened once, so 3,400 rounds without it do not prove it gone. [What it most likely waited for](../2027-01-01-torn-timeout/#the-likely-cause-the-logs-lock) is the log of the dead monitor. These rounds ran on an earlier form of patch 0012, which left out one line of that log. The patch as it is now leaves out all of them, and is otherwise the same. If it comes again, `prove/kills` now writes down what each thread of the keeper and the monitor waits on, and whether the machine comes back later.
