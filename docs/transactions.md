# A transaction across two monitors

A VM that still answers a ping can have a broken application. This experiment asks whether a database transaction can finish on a different monitor from the one it started on.

Two virtax guests share a private network. One runs SQLite with WAL and full synchronization. The other holds one TCP connection for the entire experiment. There is no reconnect or client retry. Each transfer subtracts cents from one account and adds them to another. It also writes a numbered receipt in the same transaction.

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

## Reproduce

On a disposable virtax 0.1.25 worker with the patched monitor installed from `out/virtax-vmm`, use a second compatible binary. CI strips the original binary to exercise executable replacement with identical source.

```sh
. ~/virtax/env
strip -o out/virtax-vmm.new out/virtax-vmm
sudo --preserve-env=VIRTAX_API,VIRTAX_API_KEY env "PATH=$PATH" python3 prove/transactions out/virtax-vmm.new out/virtax-vmm
```

This changes the installed monitor on the worker and leaves two VMs and their network behind. Inspect `transactions.json` before discarding the test host. A failed run may leave the second build installed. The [CI job](../.github/workflows/prove.yml) uploads the report even after a failed handoff.

On a development machine with Python 3 and local TCP, run `python3 -m unittest discover -s tests -p test_ledger.py`. It runs both ends of the application protocol on loopback without a VM or a monitor kill.

## Limits

These are controlled pauses around a transaction. No signal is timed inside SQLite's commit syscall. The deliberate synchronization makes this unsuitable for measuring typical latency. This does not establish durability after a power cut, a host failure, an application crash or a client retry. The [randomized stress runs](../README.md#results) measure latency separately.
