# Frozen monitor campaign

[Run 53296146085](https://github.com/LSUDOKO/nine-lives/actions/runs/53296146085) on
[5a38ac8](https://github.com/LSUDOKO/nine-lives/tree/5a38ac892f95ae5052f0e4677228ddd516216ce2).
The [criteria](../../WATCHDOG.md) preceded the experiment. Each job used
a separate disposable Linux KVM runner. The JSON files are unchanged
from the Actions archives. Archive digests were checked against GitHub.

| File | Artifact | Interpretation |
| --- | --- | --- |
| [kills.json](kills.json) | watchdog-freezes | 100 SIGSTOPs in the ordinary build. Each row records the prior life, replacement PID, detection interval, handover, disk and observed request latency. |
| [points.json](points.json) | watchdog-hangs | 29 attempts, 28 fired. One missed attempt is retained and excluded. The two parked threads are separate from the 26 process-wide stops. |
| [off.json](off.json) | watchdog-off | With no marker, the connected client timed out. Manual SIGCONT restored progress. |
| [guarded.json](guarded.json) | watchdog-guarded | Direct I/O, delayed storage, paused stop, capture, hibernate and wake. |

At heir and disk points the test kills the previous owner to enter handover.
The elapsed interval starts before arming and includes takeover and disk
readiness. It is not a measurement of a connected client's latency there.
The first eleven heir locations and both disk locations took about 15 s.
The 100-freeze test separately measures a client in a second VM.
The controls sample one workload and cannot establish a general false-kill rate.

Run `python3 -m unittest discover -s tests -p test_watchdog.py` to audit the
receipts and verify deliberate deletion, duplication and failure mutations.
