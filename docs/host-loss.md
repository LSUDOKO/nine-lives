# What if the original host goes offline?

## Power confirmation for a Virtax recovery point

Use this mode only with an independent control plane and storage, a reachable BMC and **external restart inhibition** for the source. A BMC reports power. It cannot guarantee that an operator or a cluster scheduler will never turn the source back on. Disable automatic source restarts, keep the hardware fenced through reconciliation and prevent alternate controllers from starting another copy.

Before enrollment, map the actual worker ID to a hardware UUID using trusted inventory. Choose a different destination worker. The three voting guests need persistent /votes volumes and must all run away from the original worker. Follow the [voter prerequisites](quorum.md). Create a private mode 0600 configuration on each watcher, outside this repository. Give it the following keys.

| Key | Value |
|---|---|
| worker | Original Virtax worker ID |
| host | BMC DNS name with a trusted HTTPS certificate |
| system | Redfish ComputerSystem resource ID |
| uuid | Physical system UUID from the trusted inventory |
| token | Current read-only Redfish session token |
| ca_file | Optional absolute path to a private CA certificate |

Use the same hardware mapping at enrollment and takeover. Supply an unexpired credential on each invocation. Rotate sessions before a watch expires. A watch loads its configuration once. Never include tokens in the manifest, evidence, command line or Git.

```sh
python3 -m experiments.watch arm ./enrollment "$SOURCE" \
  --members "$V0" "$V1" "$V2" --network "$ISOLATED_NET" \
  --target "$OTHER_WORKER" --power-config "$PRIVATE_CONFIG"
python3 -m experiments.watch watch ./enrollment/state.json ./watcher-a \
  --seconds 3600 --power-config "$PRIVATE_CONFIG"
```

Enrollment reads the source while On and requires PowerRestorePolicy AlwaysOff. During recovery the source must be stopped in Virtax and Off at the matching BMC. The gate checks again before creating a machine. A missing controller, an expired credential, an offline worker whose VM remains marked running, or an ambiguous response blocks recovery. If a later check fails after creation, inspect the private operation journal and reconcile before any retry. A failed check does not undo a creation already accepted by the API. As in the ordinary watcher, recovery uses the last captured point and can lose subsequent writes.

This is a **read-only** Redfish integration. The local tests simulate responses, including power returning between checks. The ordinary KVM workflows exercise recovery without a physical BMC. No physical power test was available.

## Continuing a client session without waiting for a remote reply

In the [original two-runner experiment](warm.md), a 20-second missing-message timeout was on the critical path. The destination now owns the only externally visible output stream before the failure. This trades an already running second copy and a surviving authority for continued service.

1. A synthetic two-CPU Linux guest runs in QEMU/KVM. The source transfers the checkpoint after four inputs. The destination verifies the digest and imports the image paused. Both execute input five. The destination checks the response and opens a persistent input stream to a SQLite writer inside its Virtax 0.1.30 VM.
2. Input six starts the timer. The destination submits the remote work asynchronously, resumes the local copy, checks its Linux identity and computed transition, and requires a matching SQLite receipt. Each receipt and ledger row commit in a single transaction with synchronous FULL. The source independently executes input six, withholds its reply and kills QEMU and its Virtax service groups. Its runner kernel and reporting process survive.
3. The test harness sends a postmortem artifact after confirming loss. It cannot promote the destination or unblock a client request. It marks when the observer knew the source was gone. We require at least 30 subsequent writes, then reread the complete ledger and replies using a separate database connection and check SQLite integrity. Offline replay compares the unpublished result with the destination result.

The sampled times start before local dispatch and end at the checked receipt. The first includes scheduling the remote request, not its delivery. The client loop sleeps 25 ms between writes. Provisioning, migration, request five, opening the persistent journal channel and remote failure detection are outside the timed loop. The first reply can precede the actual kill. The measurements cover continuity through source loss, **not power-loss detection or remote round-trip time**. This synthetic workload differs from the loaded four-guest benchmark.

Only the destination can commit client-visible effects. A partitioned source cannot publish another result in this isolated setup. Do not apply that assumption to a VM with independent network or disk effects. Loss of the destination, reboot of its temporary ledger, new replica construction and transparent execution of arbitrary SMP workloads across machines remain outside this test. The Redfish gate and this active session are separate paths.

### How to verify

Run `python3 -m unittest discover -s tests -p test_active.py` and `python3 -m unittest discover -s tests -p test_power.py`. Replay rejects missing postmortem evidence, incorrect totals, truncated timings, incorrect guest identities and conflicting results. The writer test runs a real SQLite subprocess, sends an invalid transition and verifies that only the previous complete receipt remains.

For a fresh trial run Linux memory takeover on two disposable GitHub runners. Never use a guest with private data. This lab exchanges the synthetic machine's RAM through Actions artifacts. The [archive](../evidence/2027-01-01-active) contains the extracted JSON records compressed with gzip and the original GitHub ZIP digests. To audit two extracted files directly run `ACTIVE=yes python3 -m experiments.linux.move source.json destination.json`. Output is the first duration in ms, the maximum in ms and the count at or above 100 ms.

### Results

| Independent KVM pair | First timed request (ms) | Maximum of 300 (ms) | At least 100 ms | Last request when loss observed | Further commits |
|---|---:|---:|---:|---:|---:|
| [First](https://github.com/LSUDOKO/nine-lives/actions/runs/53191277900) | 8.120 | 11.909 | 0 | 159 | 146 |
| [Repeat](https://github.com/LSUDOKO/nine-lives/actions/runs/53191618909) | 9.218 | 10.831 | 0 | 175 | 130 |

Both surviving logs contained all 305 rows including the five untimed setup inputs. The total of 276 commits after confirmation is a lower bound on work completed after loss. The runners reported the failure asynchronously. A precise physical failure timestamp is unavailable.
