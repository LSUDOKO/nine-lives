# PostgreSQL with continuous writes during worker loss

> Historical session test. PostgreSQL used /tmp/db, which may be memory-backed. See the [dedicated Virtax disk rerun](../2027-01-02-encoding) for disk-backed evidence.

One database VM. A separate client VM holds 16 transactions open after both
wallet updates. Another 16 sessions write continuously without a rate limit.
Each connection runs one psql process. No SQL connection is recreated.
Each trial uses one disposable KVM runner. Its workers share the host kernel,
control plane and storage pool. **Independent host termination remains untested
for this workload.** The [separate AWS experiment](../../docs/lost-server.md)
used a different application.

## Measurements

The [first strict run](https://github.com/LSUDOKO/nine-lives/actions/runs/53306016679)
saved [32,328 receipts](receipts.tsv.gz) and the [database and session
checks](chain.json). The 16 held sessions each completed three transfers.
The three losses affected the same VM, with a new standby armed before
each loss. Every continuous session made progress after each takeover.

| Worker change | Writes in pre-fault window | Window (s) | Writes/s | Time to observe all 16 held commits (ms) |
| --- | ---: | ---: | ---: | ---: |
| pg1 → pg2 | 748 | 5.012 | 149 | 3999.86 |
| pg2 → pg3 | 767 | 5.015 | 153 | 3990.64 |
| pg3 → pg4 | 777 | 5.014 | 155 | 3996.38 |

The [repeat on main](https://github.com/LSUDOKO/nine-lives/actions/runs/53306428858)
used another runner. It recorded [36,808 receipts](repeat/receipts.tsv.gz)
and [48 more interrupted transfers](repeat/chain.json). The two runs
total 69,136 continuous writes and 96 interrupted transfers. Each VM
experienced three losses.

| Worker change | Writes in pre-fault window | Window (s) | Writes/s | Time to observe all 16 held commits (ms) |
| --- | ---: | ---: | ---: | ---: |
| pg1 → pg2 | 1494 | 5.018 | 298 | 4016.56 |
| pg2 → pg3 | 1537 | 5.014 | 307 | 4030.91 |
| pg3 → pg4 | 1445 | 5.019 | 288 | 4015.55 |

## Cost and control

The [stock run](https://github.com/LSUDOKO/nine-lives/actions/runs/53306016663)
observed 5,927 writes/s before the first cut. After a one-second drain it
recorded [no new receipts](unprotected.json) over 15 seconds. No held
transaction completed in that window. Protection has a substantial cost.
The jobs ran on different runners, so these rates cannot isolate the cost
of replication alone. The total receipt count includes time before
protection was armed, between takeovers and draining the input queues.

The earlier [development run](https://github.com/LSUDOKO/nine-lives/actions/runs/53305238105)
recorded 27,680 writes. It compared counts across each cut without a
separate baseline after promotion. Exclude it from strict totals.

## Reproduce

From the repository root, run

```sh
python3 -m unittest discover -s tests -p 'test_loaded_evidence.py'
python3 -m experiments.pg_chain.verify evidence/2027-01-02-pg-loaded --environment namespaces
```

The verifier compares all client sequence numbers, backend PIDs, TCP source
ports and temporary tokens to the ledger summary after PostgreSQL restart.
The primary key, exact count, minimum and maximum constrain each sequence.
The live SQL check also verifies the 1 KiB payload in each row. The archive
is grouped by writer. It cannot reconstruct global transaction order or
continuous client downtime. Times above include injection, client release
and polling. See [the protocol](../../experiments/pg_chain) and
[the hosted workflow](../../.github/workflows/pg-chain.yml).
