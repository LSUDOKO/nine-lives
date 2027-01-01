# Experiments beside the proofs

The proofs of this project ask one thing: does the machine go on, with nothing lost? These experiments ask what a program in
the machine, and its customers, see of it. They ran on builds of 29 December 2026 to 1 January 2027, on virtax 0.1.25, 0.1.26
and 0.1.30, and each says which. Some use experimental patches from [`benchmarks/`](../benchmarks) that no release has.

## Payments

On a second [Virtax](https://virtax.dev) machine I retried payment 9 for 153 cents. The first machine marked it as a duplicate and showed one receipt. I tested retries on both sides of commit, with sudden crashes and planned replacements. **Four missing replies, four payments, no second debit.** [Read the experiment and replay the ledger](author-report.md).

**A SQLite transfer started under one monitor and finished under another.** In [the two-VM run](../evidence/2026-12-29-transfers/transactions.json), a client held one TCP connection through three monitor kills and two live switches. Five transfers committed and one rolled back. The accounts finished with 9,677 and 323 cents, exactly the original 10,000. [Experiment and controls](transactions.md) · [Guest code](../prove/guest/ledger.py) · [Host orchestration](../prove/transactions)

**I repeated the payment test and killed both the monitor and its only keeper.** With kernel rescue on Virtax 0.1.30, the same guest survived five paired kills and four planned replacements. The second VM verified nine receipts and balances of 9,099 and 901 cents. Without rescue, the server stopped at the first paired kill. [Replay both runs](../evidence/2027-01-01-payment-loss).

Each payment needs an ID that lasts, in the application: Nine Lives keeps the machine, and does not make a retry safe by itself. [The whole test](transactions.md).

## A client with a deadline

**The client deadline remains open.** On Virtax 0.1.30 I tested a worker that prepares memory in the order the guest will read it. Across two KVM hosts at 50 requests per second, [the repeat trial](../evidence/2027-01-01-sweep/#repeat-with-bounded-retries) cut replies taking at least 100 ms from 569/2,766 to 91/2,770. The worst reply fell from 432.452 to 182.822 ms. This requires a guest page list and remains experimental. [Earlier TCP timer tests](../evidence/2027-01-01-port30/#do-earlier-tcp-retries-help-the-application) used a different build.

**What does a busy client see?** In a [two-VM KVM trial](../evidence/2026-12-29-load), one TCP connection carried 5,792 timed requests through 30 crashes and 30 planned replacements while the server hashed data and completed 21,380 synced disk writes with readback. During planned replacements, the slowest request took 433 ms with demand paging and 211 ms with two experimental background workers. Even with those workers, every replacement window had a request above 100 ms. Check your application's timeout before scheduling an update.

Try a different latency target with `./try --offline --budget-ms 50`. At the default 100 ms, **51 of 1,000 monitor kills** had a client wait over budget. In **28** of those cases the monitor pause was within budget. The client ran in another VM. Each wait is the longest recorded slow request overlapping the kill through 100 ms after standstill, cut off at the next injection. Keeper-only events are excluded. This counts affected recovery windows, not unique requests. Exceeding the target is diagnostic and does not fail the audit.

## Memory after a takeover

**The pause is only part of the cost.** In [two runs of 20 pairs](../evidence/2026-12-29-transfers), reading one byte per page across 128 MiB took a median of 439 ms and 249 ms respectively on the first pass after recovery. The immediate repeat took under 1 ms in the median on both runs. Test the application's working set before rolling out a new build to the fleet.

**[New KVM experiment](../evidence/2026-12-29-prefault)** · Preparing memory mappings before resume reduced median time through two verified 128 MiB sweeps by 48.6% and 57.8% on two hosted runners. The monitor paused longer. This [per-guest option](../benchmarks/README.md#trying-the-policy-on-a-disposable-worker) requires an experimental build and stays off by default.

## Two keepers in place of the module

**What if the keeper dies too?** I froze the monitor so it could not replace a dead keeper, killed one of two keepers, then killed the monitor. The guest survived [100 of 100 paired failures on 0.1.25](../evidence/2027-01-01-resilience) and [100 of 100 on Virtax 0.1.30](../evidence/2027-01-01-port30/#larger-guests-with-no-rescue-module). On 0.1.30 each surviving 4 GiB guest kept one TCP session and verified 1.5 GiB of memory at the end of its run. Without the kernel module below, killing both keepers and the monitor stopped the guest on both versions. This experimental build needs no extra rescue module.

## Check all of it on a laptop

With Python 3 and Bash, from the checkout:

```sh
./try --offline
```

[The verifier](../prove/offline) reads [the archived JSON](../evidence/2026-12-28-moved), checks both failure controls and recomputes timing percentiles from 4,000 events. It also checks the recorded boot, TCP, disk and upgrade verdicts. This checks internal consistency only. [Run the live SQLite experiment](../README.md#try-it) to test your own machine.

The same command now reconciles the [two-VM ledger and both memory trials](../evidence/2026-12-29-transfers). It checks receipt order, rollback, balances, guest life transitions, randomization order and paired sweep statistics against the archived reports. It cannot authenticate those reports or reproduce their timings on your hardware.
