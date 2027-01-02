# Worker-loss test log

> Historical session test. PostgreSQL used /tmp/db, which may be memory-backed. See the [dedicated Virtax disk rerun](../2027-01-02-encoding) for disk-backed evidence.

One disposable GitHub runner per job. The cluster uses Virtax 0.1.30 and
[the pinned twin patch series](https://github.com/LSUDOKO/virtax/tree/3de47e47a4077ec9dd2bf2e3e92934cf77fc174f).
[Method and acceptance criteria](../../experiments/pg_chain/README.md).

### Protected run

[GitHub Actions](https://github.com/LSUDOKO/nine-lives/actions/runs/53302679011/job/165073609062)
at [5f3d418](https://github.com/LSUDOKO/nine-lives/tree/5f3d418) produced
[chain.json](chain.json). Each row starts just before removing the primary
and ends when the observer detects all 16 completion markers. This includes
fault injection, client release and polling.

| Primary → standby | KVM holder PID change | Same open transactions committed | Elapsed ms |
| --- | --- | ---: | ---: |
| pg1 → pg2 | 7520 → 7660 | 16 | 3984.30 |
| pg2 → pg3 | 7660 → 7805 | 16 | 3983.81 |
| pg3 → pg4 | 7805 → 7947 | 16 | 3978.11 |

Each source lost its worker, storage daemon, keeper, VMM and network namespace.
The previous standby became the next primary. The client's script waited
between the writes and COMMIT at each cut. Its temporary token, TCP port,
backend PID and current transaction ID had to survive. Across 208 client
observations there were 16 session identities. After the last round the
database passed heap, index and offline checksum checks. All 48 receipts,
48 transfers and 32 wallet balances matched after restart.

This measures a staged transaction boundary. It excludes failures during
standby creation, a saturated workload, and loss of the common host or pool.
A standby was rearmed before each fault. Run the offline audit from the root
with `python3 -m unittest discover -s tests -p test_pg_chain.py`. It changes
the saved identities, transaction IDs and ledger in memory to check that a
false success is rejected.

### Repeat on a fresh KVM runner

[Run at e728b33](https://github.com/LSUDOKO/nine-lives/actions/runs/53302709699/job/165075930858)
produced [repeat.json](repeat.json). The KVM holders changed from 8295 to
8471 to 8644 to 8815. All three rounds kept the 16 original connections,
with times of 4077.35, 4100.61 and 4081.26 ms. This used the namespace
mode. The external EC2 observer has mocked tests only. Neither transcript
establishes session continuity through independent server terminations.

### Control

[No standby](https://github.com/LSUDOKO/nine-lives/actions/runs/53302061485)
on stock Virtax reached all 16 open transactions. The 48 observations
(one session, one acknowledgement and one uncommitted transfer per writer)
were unchanged 15 seconds after removal. [Control transcript](unprotected.json).

### Setup and failed attempts

* [Build](https://github.com/LSUDOKO/nine-lives/actions/runs/53300426190) stopped at the upstream Go version check. The workflow now pins Go 1.27.5 and fetches the image module dependencies before building.
* [Image import](https://github.com/LSUDOKO/nine-lives/actions/runs/53300930966) failed on an isolated worker that could not use the runner's loopback DNS resolver. Import now precedes worker creation.
* [Provisioning](https://github.com/LSUDOKO/nine-lives/actions/runs/53301175184) timed out. The default pool had one 64 GiB allocation unit, already handed to the original worker. Each worker can now acquire its own allocation in the common sparse file.
* [Worker join](https://github.com/LSUDOKO/nine-lives/actions/runs/53301626609) saw a transient supported rule range of 1–1 while the cluster required 16. Retry the join after the service starts. The cluster still enforces compatibility.
* [A parallel run of the earlier build](https://github.com/LSUDOKO/nine-lives/actions/runs/53302350440) also failed at round zero before any primary was removed.
* [First memory copy](https://github.com/LSUDOKO/nine-lives/actions/runs/53302050342) stopped before the first fault with EINVAL. On one kernel, source and standby used the same VM memory name, and overlapping mappings are refused. The [lab-only change](../../experiments/pg_chain/netns.patch) gives each worker its own name. No fault injection before a confirmed standby counts as a takeover.
