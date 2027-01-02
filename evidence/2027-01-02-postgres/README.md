# PostgreSQL continuity on Virtax 0.1.30

These are separate tests. A confirmed payment, an uncommitted transfer and an uninterrupted SQL session have different survival requirements.

## Three guests on one KVM runner

The [test](../../experiments/pg_loss.py) uses a primary, a physical streaming standby and an independent client VM. Each of 16 psql connections sets synchronous_commit to remote_apply. The client records 32 responses per connection **after COMMIT**. It then pauses inside separate transactions that have debited and credited unique accounts. The injector checks all 16 backend IDs against pg_stat_activity and records one additional confirmed payment outside the application log to model a lost response. Both the monitor and keeper die via cgroup.kill. Two pidfds confirm exit.

* With kernel retention, the original 16 backends must finish the 16 pending transfers on the original boot. A lost session fails this run.
* Without retention the primary VM is gone. Only after Virtax reports stopped and the original owner has exited may PostgreSQL promote the standby. The 16 unfinished transfers must leave **no** money movement. This case uses new connections.

Each survivor must show 513 payments before retry, return duplicate for the same amount, reject reuse with a conflicting amount, and accept payment 514. The final balances must be 867,645 and 132,355 cents. A deliberate database restart follows the session checks. The client reads every receipt and wallet again and the test runs pg_amcheck. The readiness interval includes fault injection and lab commands. It is not query latency.

The [first run](https://github.com/LSUDOKO/nine-lives/actions/runs/53298959489) in [first/](first) checked open message rows before adding independent wallet balances, restart and integrity checks. Do not count it as a pass of those later requirements.

## Independent KVM runners

The [second test](../../experiments/pg_pair.py) has two independent Virtax installations with separate boot IDs and two PostgreSQL servers. The relay carries synthetic bounded batches. Each server runs its own 16 SQL sessions. The destination records the application's acknowledgements only after its local transactions commit. The source disappears at a randomly selected batch after commit, before sending that batch's reply, with the next 16 transactions open.

The external lab controller disables service restarts and kills the source Virtax control, worker, storage and ingress groups. The surviving runner requires a matching loss record before becoming the only writer. An absent reply alone never authorizes takeover. It reconciles the uncertain batch, tests duplicate and conflicting retries, restarts PostgreSQL and compares every saved acknowledgement to the database. The workflow's last job repeats the comparison from both artifacts.

This is application-specific mirroring. Neither arbitrary PostgreSQL sessions nor arbitrary WAL are transferred across runners. The source runner OS stays alive to confirm service exits. A physical power cut without a surviving witness would require external fencing. The relay uses GitHub artifacts and is unsuitable for latency measurements.

[The failed first attempt](https://github.com/LSUDOKO/nine-lives/actions/runs/53299118949) is in [unconfirmed/](unconfirmed). The destination refused promotion because the verifier expected an executable named virtax-storage. The storage unit actually runs virtax-worker with a storage subcommand. The corrected verifier checks distinct systemd service PIDs, cgroup membership and zero MainPID after the cut.

## Recorded outcomes

| KVM run | Result | Raw reports |
| --- | --- | --- |
| [Kernel retention](https://github.com/LSUDOKO/nine-lives/actions/runs/53299276149/job/165061183428) | 512 of 512 retained, 16 of 16 transfers committed on original backends. 295.84 ms to the client barrier completing. | [held.json](held.json) |
| [Primary VM lost](https://github.com/LSUDOKO/nine-lives/actions/runs/53299276149/job/165061183651) | 512 of 512 retained, 16 of 16 transfers rolled back. 1,496.01 ms through verification of promotion. | [loss.json](loss.json) |
| [Source installation lost](https://github.com/LSUDOKO/nine-lives/actions/runs/53299440734) | Four 16-payment batches acknowledged before the failure. Batch five committed at the primary without a reply and completed at the new owner. Three more batches followed. All 128 payments matched after restart, balances 8,875 and 1,125. | [source](source.json) · [destination](destination.json) · [acknowledgements](ack.jsonl) |

Each row describes one run. The first two timings have different endpoints. The last row counts application payments once even though the two databases can both contain a copy. An acknowledgement is a durable entry in the destination's application log. The service-loss test checks the failure of one installation with a surviving host-side controller, not the disappearance of an entire physical host.

## Reproduction

Run the [three-guest](../../.github/workflows/pg-loss.yml) and [two-runner](../../.github/workflows/pg-pair.yml) workflows with workflow_dispatch on disposable GitHub-hosted x86-64 KVM runners. Use the workflow files as the entry points. The injectors kill lab service groups or a VM's owners. Do not run them on machines that serve other workloads.

For offline verification run `python3 -m unittest discover -s tests -p test_pg_evidence.py`. The test recomputes expected receipts, balances, wallet outcomes, session identities and takeover order. It rejects deliberate mutations of the observations. The JSON and JSONL files were extracted from the Actions artifacts after comparing archive SHA-256 digests with GitHub's metadata.
