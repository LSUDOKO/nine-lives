# Can a client keep writing while a monitor disappears?

## Prewarm an isolated Virtax service

Before serving the first request, capture a single-disk Linux machine, fork its disk and start a copy from that point. Both copies are active. A byte gateway duplicates the client's TCP input. It compares responses until the primary disconnects or times out and only releases bytes already produced by the replica. A mismatch terminates the session. The client keeps its original connection.

This requires deterministic output, one gateway, a reliable replica and **no external effects outside that gateway**. Two independently running copies could both send an email, bill a card or write to the same external database. Never run this on a guest with such access. Isolate both copies, including egress. They can share secrets, RNG state and a boot ID. Do not expose either backend directly.

On a disposable Virtax 0.1.30 cluster with an isolated test network and a single-disk source waiting for input, run

```sh
python3 -m experiments.standby ./pair "$SOURCE" --network "$PRIVATE_NET" \
  --isolated --target "$OTHER_WORKER"
```

The tool checks placement when given a target. Omit the target for a one-worker trial. Keep the private journal in `pair/state.json`. If creation was interrupted, inspect the reported phase and reconcile resources in Virtax before retrying. Check application readiness and identity. On a separate gateway that can reach both addresses, substitute the primary and replica IPs printed above and the application's TCP port.

```sh
python3 -m experiments.tcp_guard --listen 127.0.0.1:9000 \
  --primary "$PRIMARY:7000" --replica "$REPLICA:7000" --timeout 0.035 --preconnect
```

The gateway serves one connection. This deadline applies to individual primary socket operations. It cannot bound application or replica latency. The gateway and replica must survive and no other client may change either copy. The path cannot rebuild a lost replica. Tear down the disposable machines, disks and points after testing.

## What the measurements include

The [warm trial](../experiments/warm.py) uses four stock Virtax guests on one KVM worker. Both service copies run two CPU burners and a loop that writes, syncs, reads and verifies 256 KiB blocks with direct I/O. Each has four virtual CPUs and 256 MiB RAM. The buyer sends 300 sequential requests, sleeping 5 ms between them. The service commits each SQLite write with synchronous FULL before responding. The harness kills the primary VMM by pidfd after request 30 is observed. The observer validates every running total and all 300 rows on the survivor.

The first response without primary comparison is a client-side measurement. It includes socket and application time. The request may start after the kill. It does not measure elapsed time from SIGKILL. This workload differs from the fixed-rate benchmark and the cold voter-based recovery path.

| Trial | First response without comparison | That request (ms) | Slowest of 300 (ms) | At least 100 ms |
|---|---:|---:|---:|---:|
| [Original](https://github.com/LSUDOKO/nine-lives/actions/runs/53189500259/attempts/1) | 35 | 39.759 | 98.931 | 0 |
| [Process identity](https://github.com/LSUDOKO/nine-lives/actions/runs/53190229642) | 34 | 42.639 | 112.314 | 1 |
| [Operator command](https://github.com/LSUDOKO/nine-lives/actions/runs/53190234470) | 47 | 39.118 | 109.354 | 1 |

Request one was slowest in all three trials. The listener accepted the client before connecting to either backend. We therefore tested connecting both backends before listening. This moves setup into provisioning. It keeps the first measured request and the same workload.

The original trial read a nonce file. [A repeat](https://github.com/LSUDOKO/nine-lives/actions/runs/53189500259/attempts/2) and [the initial operator test](https://github.com/LSUDOKO/nine-lives/actions/runs/53190080516) started before that file existed. Neither reached a transaction. The corrected trials wait for a local socket and query a random token held by the server process before capture, after cloning and after primary loss. Each trial checks disk history independently.

[The three preconnected trials](https://github.com/LSUDOKO/nine-lives/actions/runs/53190598002) kept all 900 measured writes below 100 ms. The observer waited for the listener without using its single connection. Each backend still ran the full load. The [ordinary gateway control](https://github.com/LSUDOKO/nine-lives/actions/runs/53190598123) also passed.

| Trial | First request (ms) | First response without comparison | That request (ms) | Maximum (ms) |
|---|---:|---:|---:|---:|
| 1 | 20.225 | 37 | 44.086 | 44.086 |
| 2 | 30.937 | 39 | 37.045 | 37.045 |
| 3 | 43.231 | 35 | 37.664 | 43.231 |

These are observed maxima on disposable runners. The comparison changes the readiness condition and connection order together. Neither an upper bound nor cross-host network latency follows from three runs. The connection is established before request timing starts in all trials.

## Can a whole Linux kernel continue on a second runner?

This section describes the original timeout-based run. The current [active experiment](host-loss.md) records receipts on the destination while the primary disappears. The old two-runner records remain reproducible offline.

[This separate test](https://github.com/LSUDOKO/nine-lives/actions/runs/53190191474) ran on two Ubuntu runners with distinct boot IDs. Each hosted a Virtax SQLite witness. A separate QEMU/KVM guest ran a two-vCPU Linux kernel with an initramfs service. Its only application I/O was the serial stream. The guest had no network, persistent disks or credentials. It has no migration callback.

1. The primary executed inputs 1–4. The source stopped its CPUs and exported a QEMU migration stream. The destination checked its SHA-256 and loaded it paused. The source continued on its original runner.
2. Both copies independently handled input 5. The controller checked that their Linux boot IDs, random RAM values, CPU counts, sequence numbers and totals matched before proceeding.
3. The primary handled input 6. The harness killed QEMU and the source Virtax service groups before returning the answer. The destination saw no reply. It resumed its waiting copy, executed input 6 and continued to 10. The two independent records agree on the withheld answer. The destination ledger holds exactly ten entries and switches epoch at six.

The first serial response took **7.065 ms from the resume command**. The interval from dispatch of input 6 through the durable destination receipt took **22,518.521 ms**, including the 20-second missing-artifact timeout. Neither includes the earlier checkpoint transfer. The ledger records are driven by the controller. They do not turn arbitrary outside effects into exactly-once operations.

Both copies executed the same fifth request on different runners. QEMU supplies CPU, memory and device migration. Virtax hosts the witnesses. A single Linux SMP kernel spanning physical machines, native Virtax point export across independent clusters, arbitrary disk or network continuity and physical power fencing are unproven. A timeout is safe here only because the primary has no independent path to publish effects. Never exchange guest memory this way outside a trusted synthetic lab.

[First setup](https://github.com/LSUDOKO/nine-lives/actions/runs/53189677467) collided with the repository kernel directory. [An intermediate run](https://github.com/LSUDOKO/nine-lives/actions/runs/53189856894) was cancelled during the path fix. [The next attempt](https://github.com/LSUDOKO/nine-lives/actions/runs/53189872353) lost its serial console and the waiting peer was cancelled. The successful configuration uses Ubuntu 24.04, the Nehalem CPU model and 512 MiB of guest RAM. The changes were tested together.

## Replay

Run `python3 -m unittest discover -s tests -p test_warm.py` and `python3 -m unittest discover -s tests -p test_linux_relay.py`. Tests read the [archived reports](../evidence/2027-01-01-warm), recompute measurements and reject altered identities, missing records and invalid placements. For live trials use Warm Linux point and Linux memory takeover on fresh, disposable GitHub KVM runners. The archived records exclude the raw migration stream.
