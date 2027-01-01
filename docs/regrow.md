# Can the replacement survive another loss?

A service with two copies can lose one and keep answering. The next loss is harder. The survivor may have accepted more payments since the last checkpoint, the replacement may need a different storage layout, and callers are still connected. This experiment makes a new pair before taking away the older survivor.

## What runs

A buyer and a gateway run in separate Virtax guests. The buyer uses one TCP connection for 300 payments. The gateway serializes the requests, sends them to the two private SQLite servers and compares the results. The workload uses no independent external effects. Only the gateway answers the buyer.

The fixture chooses a payment on the original machine *after* it creates the first copy. The selected writer commits its debit, records a local marker and hangs without replying. The gateway sees a socket timeout. The test controller checks the marker and kills that specific monitor through a pidfd. The survivor processes the unanswered request. The old machine cannot return a competing answer through the closed gateway socket.

The gateway closes the backend connection at a request boundary and keeps the buyer connected. The controller temporarily increases the survivor's CPU count, captures a fresh native Virtax point and copies its disk. While the new guest is being prepared, the survivor handles 32 more payments. The gateway keeps that suffix in memory. It waits at the bound if the clone is still starting.

The first clone deliberately attempts an invalid schema conversion. SQLite rejects the last insert after the old table has already been dropped inside the transaction. The code checks rollback, retries the conversion and replays the suffix. Only after the boot ID, process nonce, ledger digest, running totals, database integrity and full row lists agree can the new pair serve together. Both machines return to one CPU. The controller repeats the fault on the older survivor so the converted copy must carry the next recovery.

## Where the ideas came from

- [As You Were](https://github.com/StephenSook/as-you-were) preserves guest state and a caller's session through a host kernel crash. Here the caller connects to a separate gateway and the backend's Linux state comes from a Virtax point.
- [Relève](https://github.com/Ayoub-ouederni/releve) converts live kernel structures across versions. Here the version boundary is a SQLite representation on the joining copy. A failed conversion must leave the old representation usable.
- [Cup of Sugar](https://github.com/Marc-Dvci/cup-of-sugar) borrows processors from another server. Here the controller uses native Virtax CPU hotplug on the same worker. The test checks online CPU counts. It makes no speedup claim.

## Boundaries

This is a controlled KVM experiment on one worker. The gateway, buyer, control plane, disk pool and surviving service must remain available. The controller knows which fixture to kill. An unexpected production disconnect needs independent fencing. The replay suffix is volatile. A second failure before the new pair is verified can still lose progress. The workload has one deterministic connection and no concurrent outside writers. Neither latency during repair nor availability of an arbitrary application is guaranteed. Run the Rebuild live pair workflow only on disposable KVM runners.

## What happened on KVM

[The passing run](https://github.com/LSUDOKO/nine-lives/actions/runs/53196208805) used six Virtax 0.1.30 machines over the lifetime of the test, three points and two distinct killed monitors. The buyer received all 300 expected replies on one TCP connection. Both final ledgers matched every row and passed SQLite integrity checking. Each reached 767,550 cents. The gateway timed out after 500 ms waiting for a silent writer. The test controller checked the commit marker and terminated the monitor before permitting the gateway to continue.

| Operation | First repair | Second repair |
|---|---:|---:|
| Unanswered payment, buyer latency | 50 · 528.041 ms | 175 · 526.195 ms |
| Next payment, including the checkpoint barrier | 51 · 954.723 ms | 176 · 587.710 ms |
| Replay range | 51–82 | 176–207 |
| First payment after rejoining | 83 · 378.193 ms | 208 · 298.871 ms |
| Survivor and replacement schema after joining | 1 and 2 | 2 and 2 |
| Online CPUs on boosted survivor, then both steady copies | 3 → 1 and 1 | 3 → 1 and 1 |

The delay figures are individual buyer requests. The work includes synchronous controller operations. Six requests exceeded 100 ms. The earlier preconnected benchmark did not restore redundancy during the measured stream.

[The first attempt](https://github.com/LSUDOKO/nine-lives/actions/runs/53196110981) used an explicit test notification instead of a socket timeout. Its verifier incorrectly expected the old schema on the second survivor. Its failed status and raw record remain in the [evidence directory](../evidence/2027-01-01-regrow). The corrected check requires schema 2 on that survivor and both final copies. Run `python3 -m unittest discover -s tests -p test_regrow.py` from the project root for offline replay, conversion rollback and tamper tests.
