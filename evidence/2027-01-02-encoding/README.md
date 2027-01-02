# When does compression help?

The [patch](../../experiments/pg_chain/standby-lz4.patch) changes the twin
worker's standby data stream. The released VMM is unchanged. Apply the patch
to [the pinned twin](https://github.com/LSUDOKO/virtax/tree/3de47e47a4077ec9dd2bf2e3e92934cf77fc174f)
and build both workers. Set `NINE_STANDBY_LZ4=1` in the primary worker's
environment to enable it. To use it after a promotion, enable it on the next
primary as well. The separate name patch used on shared-kernel runners is
unnecessary on independent hosts.

The standby advertises support in the existing handshake. The sender uses
raw data when the peer lacks support, the block is under 4 KiB or compression
does not save bytes. The receiver checks the decoded length against the
2 MiB chunk ceiling before allocation and verifies the exact output size
before replacing any prior standby state. Zero runs retain their existing
representation. Memory and disk acknowledgement still gate network output.
The [build](https://github.com/LSUDOKO/nine-lives/actions/runs/53309413585/job/165092963167)
ran two Rust codec tests. Live trials used the same patched binary on both
workers. Mixed-version operation was not exercised.

## Method

Five jobs per profile. Each job runs on a distinct GitHub-hosted KVM runner.
Inside each job, five Virtax nodes use one host kernel and backing pool. The
database moves along pg1 → pg2 → pg3 → pg4 as each active worker is removed
permanently. The client stays on pg5. Each loss destroys the source worker,
storage daemon, keeper, VMM and network namespace. **No SQL session moved
between GitHub runners.** There is no independent host power-loss claim.

Each client VM keeps 16 sessions writing continuously and 16 with transfers
held open through every loss. [SQL acceptance criteria](../../experiments/pg_chain).
Use the five-second pre-fault windows for rates. The totals include writing
outside those windows. Each job alternates compressed/raw/compressed on odd
trials or raw/compressed/raw on even ones. Confirm the encoding from worker
logs. For each metric, take the median per mode within a job, divide compressed
by raw and take the median of the five ratios. These are short measurements
on shared infrastructure, with no correction for processor or load differences.

Counters bracket the receipt samples. Bytes count outgoing traffic on both
primary and standby interfaces, including cluster and guest traffic. CPU
covers the two worker cgroups including storage and VMM processes. Neither
measure isolates the encoding routine. Throughput is committed single-row
inserts per second. Transfer completion includes fault injection and polling.

## Results

[Final run](https://github.com/LSUDOKO/nine-lives/actions/runs/53312251443)
at [5b4890e](https://github.com/LSUDOKO/nine-lives/tree/5b4890e) used a
dedicated 2 GiB Virtax data disk on every trial. All ten reports show ext4
at /data on /dev/vdb before and after the losses. Each trial checks indexes,
heaps and offline checksums, restarts PostgreSQL, then reconciles all wallets
and receipts. This is a database restart on a surviving storage pool. The
experiment does not disconnect the pool or power-cycle a server.

| Median paired change with compression | [No cap](unlimited/summary.json) | [1 Gbit/s](gigabit/summary.json) |
| --- | ---: | ---: |
| Bytes per committed write | −83.5% | −82.1% |
| Writes per second | −20.5% | +57.3% |
| Worker CPU time per write | +28.7% | +9.0% |
| Total traffic rate | −87.1% | −71.9% |
| Total worker CPU use | −1.2% | +77.2% |

| Across five trials per profile | No cap | 1 Gbit/s |
| --- | ---: | ---: |
| Reconciled background writes | 107,852 | 286,828 |
| Held transfers completed | 240/240 | 240/240 |
| Worker losses | 15 | 15 |
| Slowest observed held commit group, raw | 4064.96 ms | 4032.60 ms |
| Slowest observed held commit group, compressed | 4096.18 ms | 4055.32 ms |

On every capped runner the compressed mode produced more writes per second.
Every uncapped runner saw the reverse. For the capped profile Linux traffic
control limits each database worker's ingress to 1 Gbit/s, with 256 KiB
burst and a 100 ms queue limit. This emulates a bottleneck without adding a
WAN round trip. Queue statistics are in the individual reports. Choose
compression for bandwidth pressure with spare CPU. Leave it off on fast
local links unless measurements support a change.

The [stock control](https://github.com/LSUDOKO/nine-lives/actions/runs/53312251482)
used the same data volume configuration. After a one-second drain it saw
[15 seconds with no new receipts](unprotected.json).

## Earlier storage limitation

[Four gigabit trials failed](https://github.com/LSUDOKO/nine-lives/actions/runs/53311607734)
when PostgreSQL ran out of space extending tables or temporary files.
The old path was /tmp/db. Virtax guest init [mounts memory over /tmp](https://github.com/LSUDOKO/virtax/blob/3de47e47a4077ec9dd2bf2e3e92934cf77fc174f/guest/init/src/disks.rs#L807).
Earlier [uncapped tests](https://github.com/LSUDOKO/nine-lives/actions/runs/53309413585)
also used that path. Treat those as session continuity evidence only.
Both profiles above were rerun with the same traffic on /data/db.

## Rejected alternative

[Shortening the replication cycle](https://github.com/LSUDOKO/nine-lives/actions/runs/53308788330)
based on recent copy times preserved all transactions but reduced median
paired throughput by 62.0%. CPU time per write grew 188.4% and bytes per
write grew 119.0%. The earlier [pilot](https://github.com/LSUDOKO/nine-lives/actions/runs/53308008444)
also regressed. The final code retains the original 40 ms cycle.

## Replay

From the repository root run

```sh
for profile in unlimited gigabit; do
  python3 -m experiments.pg_chain.encoding "evidence/2027-01-02-encoding/$profile"
done
```

Each metric in the summaries lists raw, compressed and the ratio. The verifier
checks all ten SQL transcripts and compressed receipt files, the five distinct
kernels per group and the order of modes. To rerun on disposable hosted VMs,
select either profile in the [Actions workflow](../../.github/workflows/pg-chain.yml).
