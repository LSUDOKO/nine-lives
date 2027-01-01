# Which state survives?

A customer has a payment receipt. Is that payment still present when another machine takes over? The answer depends on where the receipt was recorded and which failure occurred.

| Failure | What the experiment preserved | Boundary |
|---|---|---|
| Monitor and keeper die together | PostgreSQL sessions, Redis connection, WebSocket, guest boot | The host kernel and Nine Lives module survive |
| Primary database stops | Five acknowledged payments and ten concurrent inserts | A synchronous standby on the same worker is current before promotion |
| Replay process dies six times | An HTTP queue restored from a Virtax memory point plus its SQLite journal | The controller disk and the replacement survive |
| Original runner is gone | Six SQLite entries archived before shutdown | A fresh runner starts a fresh VM. Only the uploaded history can be recovered |

[Later experiments](failover.md) use two live copies, including automatic takeover of a transaction stream after losing the primary Virtax processes without a clean shutdown. The archive results below remain separate.

## Recover a single-disk machine

The experimental [command](../experiments/rescue.py) uses the Virtax 0.1.30 CLI and Python 3. Run it from this checkout with an authenticated CLI and a private, durable controller directory. Use one controller and one authoritative directory per recovery. Disable competing restarts and isolate outgoing effects before restoring an old point. A resumed guest can repeat actions that external services already processed.

```sh
python3 -m experiments.rescue capture ./checkpoint "$MACHINE_ID"
```

This creates a new directory, waits for the point to reach the pool and checks its source and disk. It leaves the original running. Check the recorded time of the point in Virtax and retain any application log needed to cover later writes. Arrange an exclusive maintenance window. Stop the source through Virtax and independently confirm it cannot restart. The next command creates a writable disk copy and a replacement with a new network attachment.

```sh
python3 -m experiments.rescue restore ./checkpoint --network "$ISOLATED_NET" --target "$WORKER"
```

Inspect the returned replacement ID. Validate application state and replay missing durable writes before routing clients. Remove the optional target argument for scheduler placement. Preserve the original disk and point until validation completes. Account for the disk copy and point in storage cleanup.

A repeat with the same directory and arguments verifies the existing replacement. A lost answer during copying or creation leaves an uncertain operation in `state.json`. Inspect disks and machines through Virtax before taking any action. Never delete the journal to force a retry. The file lock serializes callers on one controller. A stopped state is an observation, not a distributed lease. The command cannot prevent an independent operator or scheduler from restarting the original. If the source is unreachable, recovery refuses to proceed.

[The KVM command test](https://github.com/LSUDOKO/nine-lives/actions/runs/53179437989) refused an active source, preserved the boot ID on a different machine and returned the same replacement twice. Both machines ran on worker-0. Placement on another worker in a shared cluster remains untested.

## What each client observed

### PostgreSQL 17

[A primary, standby and independent client](https://github.com/LSUDOKO/nine-lives/actions/runs/53177815430) ran on a disposable Virtax 0.1.30 installation. Three client sessions held transactions open across five handoffs. The monitor moved from Nine Lives v0.3.0 to v0.4.0, survived paired loss, reverted automatically when a test candidate killed itself, rolled back to v0.3.0 and upgraded again. The harness compared the live executable with the expected file. This tests two particular builds and a failing launch. It does not certify arbitrary ABI changes.

The paying session waited for remote application of WAL. Before promotion the standby still reported recovery mode and all five receipts. The harness forced the primary to stop, checked its process was gone, then promoted the standby. Repeating payment five returned duplicate. Reusing its ID with another amount returned conflict. Payment six succeeded. The two balances totaled 10,000 cents, with 357 cents transferred. All ten separate inserts were present. The longest monitor pause in [this record](../evidence/2027-01-01-bank/concurrent.json) was 16.537 ms. Clients reconnect for promotion.

### WebSocket and Redis

[Three guests](https://github.com/LSUDOKO/nine-lives/actions/runs/53178454124) ran a client, a WebSocket gateway and Redis 7 with an append-only file and synchronous flush. The database and gateway each lost their monitor and keeper together, then each renewed. A single WebSocket UUID and Redis client ID covered all five messages. An independent XRANGE returned all five IDs and values. These small, synchronized probes test connection survival between writes. They do not measure throughput.

### HTTP replay

[The memory point](https://github.com/LSUDOKO/nine-lives/actions/runs/53179209946) held three queue entries and a random identity in guest RAM. The witness journaled every command before sending it. Three further writes reached the original. After a confirmed stop, the replacement began at three and retained the RAM identity. The harness killed six successive replay processes after writes four, five and six, after the local phase change, after journaling seven and after sending seven. The observed prefix lengths were 3, 4, 5, 6, 6, 6 and 7. Validation compares every entry. Idempotence here depends on application keys and conflict detection.

An [earlier failed test](https://github.com/LSUDOKO/nine-lives/actions/runs/53178230848) called a missing request helper. The [corrected single interruption](https://github.com/LSUDOKO/nine-lives/actions/runs/53178254380) preceded the six-failure trial.

### SQLite on another runner

[Two independent KVM jobs](https://github.com/LSUDOKO/nine-lives/actions/runs/53178704650) used separate Virtax installations and different kernel boot IDs. The source uploaded a closed SQLite file containing three rows and a manifest of six acknowledged commands, then confirmed its VM had stopped. The next job checked archive contents against the first job's digest, restored the file, applied the suffix, exercised duplicate and conflicting retries and accepted entry seven. Another process reopened the database and verified its contents and integrity. The jobs establish separate operating-system instances. Physical placement is unknown. This protocol requires successful upload and shutdown. A host failure before upload can lose newer writes.

## Evidence and assumptions

Run `python3 -m experiments.check_continuity` from the repository root to check the [records](../evidence/2027-01-01-continuity) and recompute latency. The archive table records GitHub's ZIP digests. The two replay records replace the guest RAM marker with its SHA-256 digest. The extracted and compressed JSON files have different digests. Offline checks establish consistency of the records. Reproduce the live tests only on disposable runners using the bank, streams, point, rescue, offsite, feedback and lanes workflows. The workflows install services, create resources and in some cases load a host kernel module.

Run `model/check` with Java and curl to reproduce the [bounded TLA+ check](../model/Recovery.tla). It assumes durable replication before acknowledgement, an effective fence and weak fairness. The bound of six limits writes and epochs. TLC checks single ownership, preservation of acknowledged progress at publication and eventual publication. Removing the fence must produce a counterexample. The abstraction does not verify Linux, Rust, the CLI or failure detection.

[Keepsake](https://github.com/iftikar0016/keepsake) motivated checking acknowledgements against replicated state. [Astride](https://github.com/mohamedwael201193/astride) motivated testing transactions beyond a single machine. [As You Were](https://github.com/StephenSook/as-you-were) illustrates a different boundary, host kernel failure. Nine Lives still depends on a live host kernel for in-place continuity. No experiment here preserves a running VM through a kernel panic.

## Heavy client latency

Each window has a separate guest scheduling a request every 20 ms on one continuous TCP connection. Each reply requires checking 32,768 pages across 128 MiB. Two CPU loops and a direct disk writer with synchronized read-back must progress in every window. Delay starts at scheduled arrival, including any queueing. A late reply takes at least 100 ms. Each trial mixes 30 unplanned deaths with 30 renewals, with 20 transitions for each policy.

[Adaptive lead](https://github.com/LSUDOKO/nine-lives/actions/runs/53177936343) rotates the first page in a guest-supplied scan order. It learns separately for crashes and renewals from prior worst delays. [Parallel preparation](https://github.com/LSUDOKO/nine-lives/actions/runs/53179068858) divides disjoint ranges between two offline KVM CPU slots. The second experiment enables immediate TCP replies in all arms. Compare policies **within** a trial because runner conditions and socket settings differ.

| Trial | Policy | Late / requests | Worst client delay (ms) | Longest monitor pause (ms) |
|---|---|---:|---:|---:|
| feedback 1 | adaptive | 17 / 1274 | 119.911 | 26.421 |
| feedback 1 | demand | 189 / 1264 | 289.756 | 17.949 |
| feedback 1 | forward | 3 / 1269 | 132.223 | 20.515 |
| feedback 2 | adaptive | 88 / 1297 | 197.477 | 28.380 |
| feedback 2 | demand | 299 / 1294 | 443.079 | 30.805 |
| feedback 2 | forward | 82 / 1309 | 192.196 | 28.827 |
| lanes 1 | demand | 302 / 1299 | 471.751 | 31.320 |
| lanes 1 | forward | 70 / 1294 | 221.869 | 30.961 |
| lanes 1 | twin | 49 / 1293 | 165.287 | 24.460 |
| lanes 2 | demand | 243 / 1345 | 325.720 | 41.882 |
| lanes 2 | forward | 230 / 1322 | 347.222 | 35.007 |
| lanes 2 | twin | 231 / 1382 | 343.354 | 71.007 |

Neither experiment supports a 100 ms worst-case claim. Adaptive preparation missed more deadlines than forward preparation on both runners. Parallel preparation improved the first runner's worst delay over forward preparation, but trailed demand paging on the second and produced a 71.007 ms monitor pause. These policies remain opt-in experiments. No default changed.
