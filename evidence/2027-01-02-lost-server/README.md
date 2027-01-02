# A machine that outlives its server: 17 turns, and a server that never came back

2 January 2027, on three AWS servers in one network: two `m8i.large` that run machines (**a** and **b**, KVM nested) and a `c8i.2xlarge` (**c**) with virtax's control node, ingress, object storage and the client. Ubuntu 26.04, Linux 7.0. The programs of a and b are virtax 0.1.30 with [the branch `nine-lives-twin`](https://github.com/LSUDOKO/virtax/tree/nine-lives-twin) at `3de47e4`. What it means, and its limits: [docs/lost-server.md](../../docs/lost-server.md).

| File | What it is |
| --- | --- |
| [`final.jsonl`](final.jsonl) | The series on the final build: 17 turns, one line each, 17 survived. In 11 the machine's own server was reset, panicked or cut off, in 2 the server that stood by was reset, and in 4 virtax's processes were killed |
| [`terminated.json`](terminated.json) | The last act: the server was terminated through the EC2 API with `SkipOsShutdown`, 92 s into a client's run of 170 s through the ingress, and never came back. What the client saw, and the disk read on the other server: 80,059 of 80,059 lines right. They are counted from the machine's last cold start, which a script of the lab had caused before [the ingress turns](ingress.jsonl). The database keeps the rows from before, as the count began again and `INSERT OR REPLACE` writes over them |
| [`ingress.jsonl`](ingress.jsonl) | Three turns with the client behind virtax's public ingress. The first does not count: the server had been reset some seconds before the client began, and what did it was not established. It also shows the count at 0, as the machine had started cold before: the control part of an aborted script had reset its server while nobody stood by |
| [`ingress-refused.jsonl`](ingress-refused.jsonl) | Four turns before those, in which the client got no connection: it ran on the ingress's own server, which virtax's public ports do not serve. The machine went to the other server each time, but no client saw it |
| [`plain.json`](plain.json) | The control: the same reset under a machine that nobody stood by. The client's connection was reset and the count was lost |
| [`outside-reset.json`](outside-reset.json), [`outside-panic.json`](outside-panic.json) | The client on a laptop far away, through the ingress. The connection held. Its own line was poor: in [`outside-nothing-lost.json`](outside-nothing-lost.json) no server was lost, and it waited up to 3.1 s all the same. So read these for the connection, not for the times. A fourth run has no result, as the laptop's line was down |
| [`cost.txt`](cost.txt) | Work in the machine with a server standing by and without, three times in turns. In the second the command was refused, as the machine was held still at that moment |
| [`first-tries.jsonl`](first-tries.jsonl), [`first-tries-2.jsonl`](first-tries-2.jsonl) | Before the disk was read anew, and then the first time that it was: 12,133 of 12,183 lines are wrong in the second turn, and the program in the machine had not noticed |
| [`earlier-1.jsonl`](earlier-1.jsonl) | With that mended: 8 of 10. In turn 1 the client came before the program had started, and in turn 5 the machine fell silent |
| [`earlier-2.jsonl`](earlier-2.jsonl) | With that mended as well: 9 of 12. The three that failed ran in a monitor of the build before, which the worker had kept in reserve. Since then an update ends those |

Check it: `python3 experiments/lost_server/summary.py evidence/2027-01-02-lost-server/final.jsonl`, and `python3 tests/test_lost_server.py`.
