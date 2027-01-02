# v0.5.1 on AWS and in CI

3 January 2027, Indian time. Four EC2 servers in us-east-1: three m8i.xlarge with nested KVM that run machines, and a c8i.xlarge with virtax's control node, ingress, object storage and the clients. virtax 0.1.30, and on the three the files of the release, downloaded as the README says. [`released.py`](../../experiments/lost_server/released.py) made all of it.

| File | What it has |
| --- | --- |
| [`released.json`](released.json) | 8 losses in a row: what was done to which server and when, who had each machine before and after, every wait of the client above its limit, and the checks at the end |
| [`receipts.tsv.gz`](receipts.tsv.gz) | Each of 109,274 commits as PostgreSQL's 16 clients were told of it: session, number, backend process, port, token |
| [`guard.log`](guard.log) | What `ninelives guard` did |
| [`cost.json`](cost.json) | What standing by costs on these servers: nobody stands by, by a clock, as released, and the same the other way round |
| [`ci/`](ci) | The same in six trials on GitHub's runners, [one run](https://github.com/LSUDOKO/nine-lives/actions/runs/53339521113) of the same patches |
| [`tested-build/`](tested-build) | Six losses in a row with [CI's build](https://github.com/LSUDOKO/nine-lives/actions/runs/53339521008) of the same patches, before the release: 8,723 answers and 79,032 commits, and every check passed. `cost.json` was measured with it too |
| [`v0.5.0/`](v0.5.0) | Six losses in a row with the files of v0.5.0, and its cost |

**The checks at the end of `released.json`:**

- every server lost had both machines or one, and another had them after
- every loss was a loss
- accounts: one TCP connection, every answer the next number
- accounts: every line on the disk, by the chain of hashes
- accounts: 1.5 GiB of its memory as it was written
- the same boots
- postgres: 16 sessions held, each commit that a client saw is there, and nothing else

**Of the run with v0.5.0.** All six losses were survived: 24,909 answers in order, every line on the disk. Its last check ended early, as `vx machine exec` met a switch of servers: the server was well, but its round came 3 s late, so the one that stood by took the machine over, and nothing was lost by it. The check was then done by hand, and restarted PostgreSQL while its clients still had commits under way. So the database has 73,409 rows, and 73,401 of them had been told to a client: no commit that a client was told of is missing, and 8 had no time to be told. `receipts.tsv.gz` was written a moment before the last of them came, and has 73,337. Since then a round that comes late is said in the worker's log.
