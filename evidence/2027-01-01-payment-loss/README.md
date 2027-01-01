# Did payment 9 survive both process deaths?

Yes. The writer committed 153 cents and closed the connection without a reply. I killed the monitor and its only keeper together. A client on a second Virtax VM sent the same request again. SQLite showed a single receipt for 153 cents. A request for 154 cents with the same ID returned a conflict.

[Real KVM run](https://github.com/LSUDOKO/nine-lives/actions/runs/53120442064) · [Tested source](https://github.com/LSUDOKO/nine-lives/tree/eab22bb) · [Protected guest](held.json) · [Unprotected control](control.json) · [Archive IDs and SHA-256 digests](artifacts.tsv)

## What happened on the two runners?

Each Ubuntu runner hosted its own pair of VMs running on Virtax 0.1.30 with the experimental monitor port. Both committed payment 1. At payment 2, the harness checked the monitor and keeper identities, moved only those processes into a fresh cgroup, wrote to `cgroup.kill` once and observed both exits through pidfds.

* Without the optional rescue module, Virtax reported the server stopped. The control records `passed: false` for ledger completion and `expected_loss: true` for the confirmed stop.
* With the module, the writer resumed, rolled back payment 2 and kept serving through four more paired kills and four planned replacements. The observer checked the server boot and session, each receipt, balances and SQLite integrity. Nine receipts moved 901 cents. The two accounts still held 10,000 cents between them.

| Payment | At interruption | Change | Monitor standstill | First retry |
|---|---|---|---:|---|
| 7 | Open, no reply | Both killed | 11.854 ms | Applied |
| 8 | Committed, no reply | Replace | 20.481 ms | Duplicate |
| 9 | Committed, no reply | Both killed | 16.407 ms | Duplicate |
| 10 | Open, no reply | Replace | 13.186 ms | Applied |

All four repeated retries returned duplicate. All four changed amounts returned conflict. The application supplies durable request IDs and transaction logic. Nine Lives preserves the running guest.

## Check it

From the repository root run `python3 experiments/replay_payments.py evidence/2027-01-01-payment-loss`. This checks internal consistency. To repeat on fresh machines, run [payment owner loss](../../.github/workflows/payment-loss.yml) in Actions. The workflow now follows the repository release pin. The archived run used the [original 0.1.30 build path](https://github.com/LSUDOKO/nine-lives/blob/eab22bb/.github/workflows/payment-loss.yml).

The longest standstill was 16.407 ms across five paired kills and 22.850 ms across four planned replacements. The client deliberately waited at transaction boundaries, so these times cannot establish a client latency bound. The replacements alternate stripped and unstripped copies of one build. This run covers one writer and one client, a surviving host kernel and intact memory. It says nothing about surviving host failure or deploying an incompatible monitor.

## Did this also work on the previous pin?

[The 0.1.25 run](https://github.com/LSUDOKO/nine-lives/actions/runs/53120988653) used [the standard build](https://github.com/LSUDOKO/nine-lives/tree/9c38641) on two fresh KVM runners. The same five paired losses and four replacements produced the same nine receipts. The control again stopped at payment 2. The longest paired loss was 18.685 ms and the longest replacement was 20.537 ms. Replay this second pair with `python3 experiments/replay_payments.py evidence/2027-01-01-payment-loss/0.1.25`. Runner differences prevent attributing timing differences to the release.
