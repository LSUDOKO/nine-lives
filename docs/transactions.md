# A transaction across two monitors

A VM that still answers a ping can have a broken application. This experiment asks whether a database transaction can finish on a different monitor from the one it started on.

Two virtax guests share a private network. One runs SQLite with WAL and full synchronization. The other holds one TCP connection for the first six transfers. The second phase deliberately loses replies and reconnects. Each transfer subtracts cents from one account and adds them to another. It also writes a numbered receipt in the same transaction.

## The six transfers

| Transfer | Cents | Where the server waits | What the host does | Expected outcome |
|---|---:|---|---|---|
| 1 | 17 | After commit | Nothing | Commit, as a control |
| 2 | 34 | After debit | Kill the monitor | Explicitly roll back after recovery |
| 3 | 51 | After debit | Kill the monitor | Credit and commit after recovery |
| 4 | 68 | After commit | Kill the monitor | Return the receipt after recovery |
| 5 | 85 | After debit | Renew to a stripped build | Credit and commit on the new build |
| 6 | 102 | After commit | Renew back to the original | Return the receipt on the original build |

The writer stops at each boundary. A separate SQLite reader checks integrity and takes a snapshot. The client checks that snapshot against its own expected balances and receipts, then tells the host it has reached the boundary. The host checks the monitor transition using the old PID, the life counter, the recorded cause and the running executable. Only then does it release the client to ask the writer to finish. The final application response follows the handoff, although the test observer already knows the state of the commit.

A pass requires a stable session and boot identifier, the correct ledger at each step and exactly five receipts after closing the writer. The balances must be 9,677 and 323 cents. SQLite's own integrity check alone would accept an incorrect credit. The local negative test inserts that error deliberately.

## What if the customer never receives confirmation?

For payments 7–10 the server closes the socket without a single reply byte. The host changes the monitor after the client observes EOF. The client then reconnects and sends the same ID and amount regardless of what happened inside SQLite. The service retains its boot ID and process token.

| ID | First writer during handoff | Monitor | First retry |
|---|---|---|---|
| 7 | Transaction open | Kill | Apply 119 cents |
| 8 | Already committed | Replace | Return existing receipt for 136 cents |
| 9 | Already committed | Kill | Return existing receipt for 153 cents |
| 10 | Transaction open | Replace back | Apply 170 cents |

The original writer closes when the retry arrives. SQLite rolls back any open transaction. An independent reader checks the pre-retry ledger. A new writer uses BEGIN IMMEDIATE to serialize the receipt lookup and any changes. Each ID is retried again, then reused with a different amount. The second retry must return the original receipt and the conflicting amount must be rejected. A fresh reader checks all receipts and both balances after every decision. The expected final state is nine receipts, 9,099 and 901 cents.

The application supplies idempotency through a unique receipt key committed with the transfer. Nine Lives keeps the guest running. Applications without durable request IDs can still double-charge. The trial uses a single client and controlled disconnects.

## Reproduce

On a disposable virtax 0.1.30 worker with the patched monitor installed from `out/virtax-vmm`, use a second compatible binary. CI strips the original binary to exercise executable replacement with identical source.

```sh
. ~/virtax/env
strip -o out/virtax-vmm.new out/virtax-vmm
sudo --preserve-env=VIRTAX_API,VIRTAX_API_KEY env "PATH=$PATH" python3 prove/transactions out/virtax-vmm.new out/virtax-vmm
```

This changes the installed monitor on the worker and leaves two VMs and their network behind. Inspect `transactions.json` before discarding the test host. A failed run may leave the second build installed. The [CI job](../.github/workflows/prove.yml) uploads the report even after a failed handoff.

On a development machine with Python 3 and local TCP, run `python3 -m unittest discover -s tests`. It runs both ends of the application protocol on loopback without a VM or a monitor kill.

To verify the downloaded report from the repository root, run

```sh
python3 -c 'import json; from prove.replay import transfers; print(transfers(json.load(open("transactions.json"))))'
```

The extended report must return 901. The archived six-transfer report returns 323.

## Limits

These are controlled pauses around a transaction. No signal is timed inside SQLite's commit syscall. The deliberate synchronization makes this unsuitable for measuring typical latency. This does not establish durability after a power cut, a host failure, an application crash or concurrent retries. The [randomized stress runs](../REFERENCE.md#results) measure latency separately.
