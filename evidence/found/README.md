# What the faults found in virtax looked like

The words of each file are as a terminal or a log had them. Lines were left out, none was changed.

| File | From | Shows |
| --- | --- | --- |
| `masked-before.txt`, `masked-after.txt` | This test run on KVM, on a laptop, 27 December 2026: virtax 0.1.23 with only the test added, then with the mend | An interrupt that is raised by its event alone while its vector is masked is lost: [boxd-sh/virtax#2419](https://github.com/boxd-sh/virtax/issues/2419) |
| `session.txt` | [Run 52014449929](https://github.com/LSUDOKO/nine-lives/actions/runs/52014449929), job "kills (nine, monitor, 100)" | Three takeovers of a hundred took five seconds, for the old session had deleted the new one's socket: [#2421](https://github.com/boxd-sh/virtax/issues/2421) |
| `session-mend-before.txt`, `session-mend-after.txt` | A test of the storage server run on a laptop, 27 December 2026: virtax 0.1.23 with only the test added, then with the second patch of [`upstream/`](../../upstream) | A session that ends after the next one began deletes the next one's socket, and leaves it with the mend |
| `nmi.txt` | [Run 52018697498](https://github.com/LSUDOKO/nine-lives/actions/runs/52018697498), job "kills (nine, mixed, 100)" | KVM refuses the state of a processor that it gave itself, with an NMI said as an exception: [#2422](https://github.com/boxd-sh/virtax/issues/2422) |
| `segment.txt` | [Run 52085921755](https://github.com/LSUDOKO/nine-lives/actions/runs/52085921755), job "kills (nine, storage, 60, 1.5)" and its `logs/worker.log` | A storage server that was killed leaves a volume that is refused from then on: [#2448](https://github.com/boxd-sh/virtax/issues/2448) |
| `segment-mend-before.txt`, `segment-mend-after.txt` | The storage engine's tests run on a laptop, 27 December 2026: virtax 0.1.23 with only the tests added, then with the patch of [`upstream/`](../../upstream) | Three tests that leave what a kill leaves fail with the words of the report, and pass with the mend |

The pictures of them are in `docs/media/found`.
