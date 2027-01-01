# The monitors came back. The client timed out.

[Extended KVM test](https://github.com/LSUDOKO/nine-lives/actions/runs/53120774349/job/164495408101) on [Virtax 0.1.30 at 648c998](https://github.com/LSUDOKO/nine-lives/tree/648c998). The shorter [100-round PR test](https://github.com/LSUDOKO/nine-lives/actions/runs/53120545480) passed. This 1,000-round test failed. It interrupts the keeper during recovery.

The monitor history showed 1,000 recoveries. Its longest standstill was 171.631 ms. The other guest saw a completed response take 13,894.18 ms, then reported a socket timeout 293 seconds into its run. Its timeout was 20 seconds. Virtax still reported the machine running. The final boot ID, in-memory sequence and disk verification were unavailable. Neither continuity nor corruption is established by these missing checks.

## Why the event timestamps cannot identify a culprit

The [client](../../prove/guest/client.py) emits its final clock samples as soon as it fails. The [host](../../prove/kills) reads them after finishing injections, the last at 924.791 seconds. The offset estimate includes time spent waiting in the pipe. The recorded adjustment of +68.34% moves a request that started around 259 seconds to 436 seconds, after the client had already stopped. Avoid attributing a network stall to a specific kill from the adjusted timestamps or per-kill waits. Response durations come from the guest directly. The clock issue cannot explain the socket timeout.

Run `python3 evidence/2027-01-01-torn-timeout/check.py` to inspect the five failed checks and reverse the timestamp adjustment approximately. A successful audit means the failure is preserved. [Original report](kills.json) · [Archive digest](artifacts.tsv)

## The shorter test also failed on a second run

The [post-merge job](https://github.com/LSUDOKO/nine-lives/actions/runs/53122292881/job/164502038718) planned 100 rounds. It confirmed 62 recoveries. Round 63 interrupted two keepers. The [journal](short.lives) records monitor 11414 handing over to 11483 with a 19.737 ms standstill. The [harness](short.json) found no qualifying successor within its time limit. The client reported a timeout 78.4 seconds into its run.

The injector can kill the child of a keeper at work. Its list of targeted children is missing from this archive, so the journal alone cannot tell us whether the injector also killed 11483. The earlier long run had a different symptom. Both remain failures. The same audit command above checks this second report against the last journal transition. [Archive ID and digest](short.tsv)
