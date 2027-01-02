# Three servers lost in a row, and nobody asks for the next one

A machine runs on the first of four workers, with the label `standby=true`. `ninelives guard` runs beside the cluster and is told of nothing. Then the worker that the machine runs on is lost for good, three times: all of its processes are killed in one step, the machine's monitor and keeper with them, and its network is taken away. Each time the guard has to find the next server by itself.

| | Five trials, small | Five trials, big |
| --- | ---: | ---: |
| The machine | 1 processor, 256 MiB | 4 processors, 4 GiB, 1.5 GiB of it filled with random data |
| Losses survived | **15 of 15** | **15 of 15** |
| TCP connections that held, with every answer in order | **5 of 5** | **5 of 5** |
| The filled memory, by its SHA-256 after the third loss | | **5 of 5** as written |

In all 39,701 answers and 101,759 blocks written to the disk and read back around the page cache, none wrong. The slowest answer took 5.4 s, and that is one that a loss held up. The boot was the same from the first to the last.

**How long the machine had nobody.** From the moment it ran again until the next server had it: 2.6 s in the median of the 20 second and third rounds, and 24.7 s at the worst. A loss in that time would have ended it.

**What the trials changed.** One worker of the cluster, `worker-0`, is virtax's own and cannot stand by. The first guard left the choice to virtax, which chose that one again and again: the machine had nobody, and the trials failed. The next guard asked others in turn, and passed five of five ([first-guard-1](first-guard-1.json) to 5). But after each loss it began anew with the servers that had failed it, and the machine had nobody for 15.2 s in the median and up to 20.6 s. The guard of these trials remembers them.

**What this is not.** The workers are network namespaces on one GitHub runner, each with its own processes, storage server and monitors, over one kernel and one disk pool. Real servers were lost [on AWS](../2027-01-02-lost-server), without the guard. The worker here is the release's with two patches for the test ([why](../../docs/lost-server.md#what-was-shown)).

[The run](https://github.com/LSUDOKO/nine-lives/actions/runs/53321125854) · [The harness](../../experiments/pg_chain/guarded.py) · [The guard](../../ninelives)
