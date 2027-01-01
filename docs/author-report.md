# What survived a missing payment reply?

A checkout submits a transfer. The socket closes before confirmation and the process running the VM disappears. When the customer tries again, do they pay twice?

I used two Virtax machines on [a disposable KVM runner](https://github.com/LSUDOKO/nine-lives/actions/runs/53058977158/job/164301459027). One ran SQLite and the other sent payments. I deliberately withheld replies at two points. An operator killed the monitor or replaced it while the original writer was at the selected point. The observer retried each payment by ID, repeated it, then tried that ID with a different amount.

## What if the keeper also dies?

I ran the same payments on Virtax 0.1.30 and killed the monitor and keeper together. With kernel rescue, the unanswered 119-cent request needed a first debit on retry. The unanswered 153-cent request already had a receipt. Without rescue the server stopped before either request, at payment 2. [Compare the protected ledger with the stopped control](../evidence/2027-01-01-payment-loss).

## What I observed in the original monitor-only test

| ID | Cents | First transaction | Monitor action | Standstill | First retry |
|---|---:|---|---|---:|---|
| 7 | 119 | Open | Kill | 12.361 ms | Applied |
| 8 | 136 | Committed | Replace | 15.839 ms | Duplicate |
| 9 | 153 | Committed | Kill | 12.938 ms | Duplicate |
| 10 | 170 | Open | Replace | 13.450 ms | Applied |

The first six operations left five receipts worth 323 cents. The four above added 578 cents. The final reader saw **nine receipts and balances of 9,099 and 901 cents**. All four second retries returned duplicate and all four conflicting amounts were rejected. See the [recorded decisions and balances](../evidence/2027-01-01-retry/transactions.json).

## Which part does the work?

* Virtax provides the machine, disks, monitor and restore machinery. Nine Lives keeps the same running guest across monitor replacement.
* SQLite rolls back an unfinished transfer when the writer closes. [The application](../prove/guest/ledger.py) serializes receipt lookup and mutation in a transaction. That is what prevents a second debit.
* [The verifier](../prove/replay.py) derives the receipt set from the schedule and checks both balances before and after each retry. A database integrity check alone would miss a perfectly valid second charge.

This test has one client. It does not measure an arbitrary crash inside SQLite commit, power loss or concurrent buyers. The pauses measure monitor standstill. The protocol deliberately waits for the operator, so these times cannot establish a 100 ms customer deadline.

## Reproduce

From the repository root, run `python3 -m unittest discover -s tests -p 'test_payment_record.py'` to replay the recorded case and `python3 -m unittest discover -s tests -p 'test_retries.py'` for local failure checks. For the live test use the transactions job in [prove.yml](../.github/workflows/prove.yml) on a disposable KVM host.

Recorded on Virtax 0.1.25 at [6653966](https://github.com/LSUDOKO/nine-lives/tree/66539668457734cfa9aea81e25702f0a6be35754). GitHub artifact 18369096388, archive SHA-256 `fc4c36a5c6f7d4f40a4427faf653c9d1eb279b7d842267e7db3e369f34e416b3`.

## Would a second database agree?

The [PostgreSQL experiment](continuity.md#postgresql-17) kept three transactions open at each of five monitor changes. After promotion I checked the receipts against the original client acknowledgements, retried the last transfer with both the same and a different amount, then made another transfer. The promoted database held six receipts and all ten writes from the other sessions. The whole balance was still there. The replica had shared the primary's worker, so I tested [archive recovery on a second runner](continuity.md#sqlite-on-another-runner) separately.

## What if the original server cannot answer at all?

I kept a second database live on another KVM runner and cut the primary's Virtax processes after a commit but before the response. The client received that answer and continued. Both trials lost the fifth reply, and both client histories agreed with every committed prefix. The slow part was waiting for the missing message through the CI artifact service. The [records](failover.md) distinguish that experiment from a four-guest TCP test and a separate read-only latency test.

The price of the read result is another fully loaded service. The interrupted stream missed 4,895 deadlines. The first valid answer from either copy missed none. I would use this for redundant reads where both copies can independently answer correctly. Writes require an ordering and durability protocol.

## What if only one survivor knows about the last update?

I interrupted the third update after two votes and before publication. One survivor had accepted the checkpoint. The other had never seen it. The new proposer adopted the accepted checkpoint. The six updates ended at 312, with one execution of the disputed slot.

I also tested recovery of a stock Linux point. Twice the returning voter had lost its grants table. One vote was insufficient and the service stayed down. With a dedicated volume, explicit synchronization and a readback check, the returning voter supplied the second vote. I verified the original boot and RAM token in 6.875 seconds including voter restart. This measures a same-worker restore. The [records and limits](quorum.md) separate it from the three-host execution experiment.

## Why did the first request take longer than failover?

In three trials the slowest transaction was always the first. The gateway had already accepted the client when it began connecting to the primary and standby. I moved those connections ahead of the listener and made the buyer wait for readiness. I kept request one in the sample. All 900 writes in the next three trials finished within 44.09 ms, including the three transitions to the surviving service. The cost is an already running copy and two reserved connections.

I also tested a different failure boundary on two KVM runners. The second Linux copy reproduced the answer I withheld on the first. Resuming it took 7.06 ms through the serial response, but waiting for the missing message and recording the result took the full interval to 22.52 seconds. The [timelines and limitations](warm.md) explain why these numbers answer different questions.

## Can writes continue while the source disappears?

I gave the destination sole authority over receipts before injecting the failure. It could commit locally even while the source was unreachable. Across two KVM pairs, the slowest of 600 timed writes took 11.91 ms. I counted 276 more commits after the harness confirmed loss of the source processes. The cost is a second running copy, deterministic computation, isolated effects and a destination that must stay alive. The [records](host-loss.md) distinguish continued service from detecting a power failure.

## What happens after the spare takes over?

I stopped the writer after it committed payment 50 and before its reply. The survivor served the buyer, gained two virtual CPUs and supplied the point for a new replica. I forced a conversion to fail after dropping the original table inside a transaction. The rollback preserved its rows. The retry upgraded the replacement, which replayed 32 writes before joining.

I then took away the older survivor at payment 175. The upgraded copy rebuilt the pair again. All 300 running totals matched on one buyer connection. The [repair timeline](regrow.md) shows the price of restoring redundancy while serving requests. The longest wait was almost a second.
