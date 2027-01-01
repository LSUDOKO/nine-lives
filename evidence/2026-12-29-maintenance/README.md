# Updating a monitor while SQLite commits

[Hosted KVM job](https://github.com/LSUDOKO/nine-lives/actions/runs/52521954582/job/162493342741) · [Receipt log](receipts.txt) · [Source](https://github.com/LSUDOKO/nine-lives/blob/cc3bd49/try)

A single writer committed numbered sales on virtax 0.1.25. The operator switched to a stripped copy of the same monitor, verified the running executable and returned to the original. The keeper and host stayed up. Each switch used a guest check that required the writer to commit another valid receipt before and after handoff.

| Stage | Last contiguous receipt | Monitor standstill | Handoff through guest verification |
|---|---:|---:|---:|
| Original | 156 | — | — |
| Candidate | 189 | 12.965 ms | 127.340 ms |
| Original restored | 221 | 14.012 ms | 123.301 ms |

The writer ID and guest boot ID match across all three checks. The precheck is excluded from readiness time. The timer includes the guest command and waiting for a new committed receipt. These two samples show continuity during planned maintenance. They are insufficient for a latency guarantee. See the [two-VM trial](../../docs/transactions.md) for a transaction that crosses the switch on an open connection.

The log excerpt begins with the first receipt snapshot and continues to the end of the command. Original ZIP artifact 18145520611 had SHA-256 `d87c6c87b79bad4b49fc0cad75b86bd83f6542c889f4bbfeef700d209387c84f`.
