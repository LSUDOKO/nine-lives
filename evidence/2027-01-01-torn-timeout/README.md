# The monitors came back. The client timed out.

[Extended KVM test](https://github.com/LSUDOKO/nine-lives/actions/runs/53120774349/job/164495408101) on [Virtax 0.1.30 at 648c998](https://github.com/LSUDOKO/nine-lives/tree/648c998). The shorter [100-round PR test](https://github.com/LSUDOKO/nine-lives/actions/runs/53120545480) passed. This 1,000-round test failed. It interrupts the keeper during recovery.

The monitor history showed 1,000 recoveries. Its longest standstill was 171.631 ms. The other guest saw a completed response take 13,894.18 ms, then reported a socket timeout 293 seconds into its run. Its timeout was 20 seconds. Virtax still reported the machine running. The final boot ID, in-memory sequence and disk verification were unavailable. Neither continuity nor corruption is established by these missing checks.

## Why the event timestamps cannot identify a culprit

The [client](../../prove/guest/client.py) emits its final clock samples as soon as it fails. The [host](../../prove/kills) reads them after finishing injections, the last at 924.791 seconds. The offset estimate includes time spent waiting in the pipe. The recorded adjustment of +68.34% moves a request that started around 259 seconds to 436 seconds, after the client had already stopped. Avoid attributing a network stall to a specific kill from the adjusted timestamps or per-kill waits. Response durations come from the guest directly. The clock issue cannot explain the socket timeout.

Run `python3 evidence/2027-01-01-torn-timeout/check.py` to inspect the five failed checks and reverse the timestamp adjustment approximately. A successful audit means the failure is preserved. [Original report](kills.json) · [Archive digest](artifacts.tsv)

## The cause: two monitors at once

At kill 160 a keeper was killed just after it had started a new monitor, 17391, and before it had noted which. The next keeper found no note, and started 17395. Both set up the machine's devices within a few milliseconds, on the same rings and the same tap:

| Time | Process | What its log or the storage server says |
| --- | --- | --- |
| 09:48:51.535552 | 17395 | the machine lives on |
| 09:48:51.536523 | 17391 | the machine is no longer to be taken on; this monitor ends |
| 09:48:51.544972 | storage server | another vmm takes the volume, earlier 17395, now 17391 |

The harness made this kill at 143.153 s. By the client's own clock, before any adjustment, its slowest answer until then had taken 147 ms. The next slow one, sent at 143.221 s, took 13,737 ms. It is the first of sixteen that took 1.6 s or longer before the timeout. I have not read the rings after the fact: that two monitors serving them is what made the stall last is an inference from this order of events.

The storage server said the same of four kills in this run, and of none in the shorter one. The first of the four, at 09:48:31, did the client no harm: there the one that was refused had ended before the other had the machine. The last two came after the client had given up. [Patch 0012](../../patches/0012-Have-one-new-monitor-at-a-time.patch) has the kernel name the new monitor before it runs its first instruction. The next keeper ends that one and waits until it is gone. Its unit test fails if either half is taken out.

## The shorter test also failed on a second run

The [post-merge job](https://github.com/LSUDOKO/nine-lives/actions/runs/53122292881/job/164502038718) planned 100 rounds. It confirmed 62 recoveries. Round 63 interrupted two keepers. The [journal](short.lives) records monitor 11414 handing over to 11483 with a 19.737 ms standstill. The [harness](short.json) found no qualifying successor within its time limit. The client reported a timeout 78.4 seconds into its run.

The injector can kill the child of a keeper at work. Its list of targeted children is missing from this archive, so the journal alone cannot tell us whether the injector also killed 11483. The earlier long run had a different symptom. Both remain failures. The same audit command above checks this second report against the last journal transition. [Archive ID and digest](short.tsv)

### The likely cause: the log's lock

Monitor 11483 had the machine at 10:06:04.945452. Its log ends 0.7 ms later, on a whole line: `the machine is restored`. The line that always follows, `listening`, never came. So it was killed as it wrote, and a thread that is killed as its `write` returns does not come back to let go of the log's lock.

Its keeper lived. The kernel module made no other, and the worker's log says at 10:06:11 that the monitor's socket took its call and did not answer. A keeper waits for nothing but the death of its monitor, with one exception that reading the code showed: if a processor was stopped in the middle of the delivery of an NMI, the code that reads it says so in the log. A monitor that takes a machine on sends such an NMI in the same millisecond. The keeper then waits for a lock that a dead thread holds.

I did not catch the keeper at it, so this is what fits and not what was seen. [Patch 0012](../../patches/0012-Have-one-new-monitor-at-a-time.patch) takes the log away from a keeper as it begins, whatever the line, and a test shows that it then waits for none.
