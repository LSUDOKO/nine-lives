# Two keepers, one takeover

A keeper normally gets replaced if it dies. That leaves a question. What if the monitor dies before it can start a replacement?

I stopped the monitor's threads first, pinned the children with Linux pidfds, killed one keeper, waited for its exit and killed the still-stopped monitor. In [the KVM run](https://github.com/LSUDOKO/nine-lives/actions/runs/53108272902) the two-guest counter kept answering on its original connection. We checked boot identity, the count, disk readback and the life number after each takeover.

| Victim before monitor death | Survived | Replies | Disk writes | Max standstill | Max client wait in recovery windows |
|---|---:|---:|---:|---:|---:|
| Original keeper | 50/50 | 8,031 | 9,643 | 33.698 ms | 55.05 ms |
| Spare keeper | 50/50 | 6,529 | 9,094 | 23.662 ms | 63.81 ms |
| Neither | 100/100 | 12,555 | 15,537 | 32.894 ms | 104.88 ms |
| Both | 0/1 | Connection lost | — | — | — |

The standstill clock begins when the lender exits. It excludes time spent freezing the monitor for injection. The final row is the negative control. The machine stopped and the client timed out.

## What changed

The [opt-in patch](../../benchmarks/dual.diff) gives each keeper a separate lender thread, stack and thread-local storage. They share the monitor's address space and open files. After the monitor exits they race a single atomic compare-and-exchange. Only the winner can use the recovery allocator, read device state or start a replacement. A new executable gets a fresh election.

This costs an extra lender and keeper per VM. It tolerates one keeper loss **before** election. It cannot rescue a winner killed after claiming the machine, loss of all three processes, a host reboot or corrupted shared state. It requires no additional rescue module beyond Virtax's normal setup. The standard binary remains unchanged.

To reproduce, run the [double failure workflow](../../.github/workflows/dual.yml) on disposable Ubuntu KVM machines. It applies this patch to the ten-patch Virtax 0.1.25 baseline and checks that the optional rescue device is absent. [Tested source](https://github.com/LSUDOKO/nine-lives/tree/2ec2f51).

## Does parallel scanning beat 100 ms?

[Separate two-host trial](https://github.com/LSUDOKO/nine-lives/actions/runs/53108012069) on Virtax 0.1.26, [source](https://github.com/LSUDOKO/nine-lives/tree/b0869d1). Each runner tried 60 handoffs. A client scheduled a request every 20 ms. Each response checked one byte from every 4 KiB page of 128 MiB while two CPU workers and a synchronous disk writer with readback ran. Each policy used TCP_NODELAY and two background KVM mapping workers. The client measured from the scheduled arrival, including time in the queue. Each cell shows late replies / total and the maximum delay.

| Guest check | Runner 1, kill | Runner 1, replace | Runner 2, kill | Runner 2, replace |
|---|---|---|---|---|
| Serial Python | 28/608 · 202.98 ms | 28/701 · 200.78 ms | 24/601 · 149.65 ms | 27/754 · 151.76 ms |
| Two native ranges | 36/601 · 197.74 ms | 50/702 · 266.29 ms | 19/608 · 140.93 ms | 22/750 · 162.58 ms |
| Four native ranges | 29/605 · 193.78 ms | 42/698 · 191.09 ms | 14/611 · 148.41 ms | 23/750 · 153.75 ms |

Four ranges reduced the worst observation on runner 1 and increased it on runner 2. Serial and four ranges missed 107 and 108 deadlines respectively. The native checker also changes the implementation language, so the comparison cannot isolate parallelism. The recorded thread CPU time excludes helper threads. Keep the serial default. **No policy met the deadline.**

## Audit the runs

Run `python3 evidence/2027-01-01-resilience/review.py` from the repository root. It reads the compressed JSON, checks consecutive recoveries and the stopped control, then recomputes the deadline counts from the original schedules. [Archive IDs and SHA-256 values](artifacts.tsv) identify the downloaded Actions ZIP files. The files here contain their JSON only.
