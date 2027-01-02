# Operating it with care

The commands are in the [README](../REFERENCE.md#use-it). This page is for a server with machines that matter: try an update on
one machine first, have the application say whether it is well, and stop at the first that is not.

## Rehearse a live update

On a fresh disposable host meeting the requirements above, install `binutils` for `strip` and run the following from this checkout.

```sh
./try --maintenance
```

In the [recorded KVM run](../evidence/2026-12-29-maintenance), the same writer advanced from 156 to 189 to 221 consecutive receipts. The VM paused for 12.965 ms on the way to the candidate and 14.012 ms on the way back.

A simulated checkout service records sales in SQLite. The demo installs a stripped copy of the same patched binary, renews just that VM, then switches it back to the original. This exercises a real executable change without claiming compatibility with an arbitrary release. It checks the running executable after each switch.

The [guest probe](../prove/guest/receipt_ready.py) opens the ledger read-only and waits for another valid receipt from the same writer. It runs before and after each switch. A database that still answers reads but has stopped writing fails this test. The host also checks the guest boot, writer ID, every receipt and SQLite integrity. The 5 s pause and 10 s readiness cutoffs are test limits. Choose your own limits from measured client timeouts.

If a check fails, the demo stops. Inspect `sudo ./ninelives history MACHINE` before continuing. The installed binary may still be the candidate. To return a healthy test guest to the original patched build, run `sudo ./ninelives install out/virtax-vmm` followed by `sudo ./ninelives renew MACHINE`. Use the full test machine ID. Reverting a monitor does not roll back committed data.

The guest stays up for inspection. The printed cleanup commands remove its disks and restore the stock monitor. They leave the cluster and host configuration in place. [Live run with 724 SQLite receipts](../evidence/2026-12-29-transfers/try.txt) · [Live CI workflow](../.github/workflows/try.yml)

## One operator at a time

A host-wide advisory lock at `/run/ninelives.lock` covers each install, undo, kill or renewal command, including guest checks. A competing change exits immediately. Status, history and dry runs remain available and may show an intermediate state. Leave the file in place. Linux releases the lock when the process exits. After an interrupted rollout inspect status and history before retrying, since a handoff may still be completing. Separate commands have separate locks. Other tools, older clients and hosts with independent /run mounts do not participate.

The CLI checks the batch for live monitors and keepers and rechecks identity before signaling. A pause over budget, an unexpected recovery or a fallback stops the rollout with a nonzero exit. The budget measures monitor standstill after the fact. Client waits can be longer. Completed renewals stay in place. To revert them, install the prior compatible patched binary and renew the affected machines.

## Stop when the application fails

When `vx` is available to the operator, add `--guest-check /opt/ready`. Nine Lives runs the executable **inside each Linux guest** with one argument, `before` or `after`, and compares the guest boot IDs. Use a read-only check that exits zero only when the service is ready. A missing command, failed check, changed boot, or 20-second timeout stops the batch. The guest needs `sh`, `cat` and the probe. The host needs a trusted `vx` on root's PATH and access to the same cluster.

```sh
sudo --preserve-env=VIRTAX_API,VIRTAX_API_KEY ./ninelives renew --guest-check /opt/ready --max-ready-ms 1500 --limit 1
```

Use `--max-ready-ms` with a guest check to stop a rollout even when the monitor pause is short. The host measures from just before handoff through the successful after-check and identity verification, including CLI overhead. The before-check is excluded. The 1,500 ms example is a stop condition for the next machine, not a timeout or a measurement of external client latency. Choose a probe that touches the working set your clients need.

[The renewal experiment](../prove/renew) checks that the guest's TCP service still answers and a fresh synced write reads back correctly. If the after-check fails, the changed guest stays on the new build for investigation. A dry run never invokes a guest command.

An update takes the way of a death, so each kill proves it as well. If the new build cannot take a machine on, the machine goes on under the build it had, and `renew` leaves the others alone.

[Two later trials checked every guest](../evidence/2026-12-29-readiness). The slowest of twelve forward handoffs took 1,414 ms through verification, including a guest service query and synced file check. The largest recorded standstill was 1,246 ms.

**With the guest check on the canary**, [all six machines switched builds and back](../evidence/2026-12-29-transfers/upgrade.json). One initial pause reached 454 ms. The experiment used a 5,000 ms cutoff, so it continued. The 100 ms example above would have stopped the batch.

## Keep checking the canary

A guest can pass its first check and fail later. After renewing one guest, copy its full ID and new life number from `ninelives status`. For example, if the canary is on life 2, continue with the other outdated guests using

```sh
sudo --preserve-env=VIRTAX_API,VIRTAX_API_KEY ./ninelives renew \
  --guest-check /opt/ready --canary mch_REPLACE_WITH_FULL_ID@2
```

The canary must be outside the selected batch. Before each signal and once at completion, the CLI runs the canary's `after` probe again. Use an idempotent check. It checks the installed executable, life, monitor and keeper before and after each probe and compares boot IDs from the first probe in this command onward. Dry runs check the selection and life only. Canary checks add wall time outside each target's readiness budget.

A failure exits nonzero. Check history before retrying, even if the final check failed after every guest changed. Completed operations remain in place. Checks sample health at boundaries. They cannot detect every transient failure or prevent changes between a check and a signal.

## Have a shorter standstill

After a kill the keeper waits until Linux has ended the monitor's two network threads, and those wait for `synchronize_rcu()`. On a server with 48 processors that was 16 ms of the 24 that a machine stood still. This has Linux do it the fast way, until the next start of the server:

```sh
echo 1 | sudo tee /sys/kernel/rcu_expedited
```

The standstill of a single machine fell to 8.5 ms, half of 300 kills each way. For good, put `rcupdate.rcu_expedited=1` on the kernel's command line.

The setting holds for everything on the server, and the kernel then interrupts processors for what it otherwise waits for. What that costs a busy server is not measured here, so Nine Lives leaves it to you. [The measurements](real-server.md#where-the-time-goes-and-how-to-have-less-of-it).
