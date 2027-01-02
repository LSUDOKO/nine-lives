# Same PostgreSQL clients across lost workers

**Acceptance criteria.** Use one PostgreSQL 17 VM and an outside Virtax VM
running 16 psql processes. Each process creates one temporary session token,
reports its PostgreSQL backend and TCP source port and runs one script. It
commits a receipt, opens a money transfer, debits and credits different
wallets and pauses before COMMIT. With a standby holding the machine and all
16 transactions open, remove the primary without guest shutdown. Release
the clients immediately after the cut. Repeat on the new owner, using fresh
workers. No original worker may return.

* Require three distinct primary losses. Record real KVM holder PIDs, the
  worker and storage processes, and observe the new KVM holder become the
  next primary. The database boot ID and address must stay fixed.
* All 16 backend IDs, temporary tokens and client ports must match across
  every cut. Check each transaction ID inside the transaction on both sides
  of the loss and in the final ledger. Require 48 interrupted transfers and
  48 preceding receipts, with no missing or duplicated row.
* After the clients finish, check indexes and heaps with pg_amcheck, shut
  down PostgreSQL, run pg_checksums, restart and reconcile all wallets.
* The stock control must reach the same first barrier with all 16 connections
  and show no client progress for 15 seconds after losing the original worker.
  A setup failure is inconclusive.

**Scope.** Isolated worker nodes on a single disposable Linux runner use
separate network namespaces, groups of processes, BPF pin trees, VMMs,
storage daemons and local directories. They share a kernel, control plane and
backing pool. Removing a whole worker leaves the other nodes alive. This
does not test the loss of the shared kernel, storage pool or a physical host.

## External EC2 observer

The separate command `python3 -m experiments.pg_chain.run --observe-ec2`
is for a **preconfigured disposable lab**. Do not use an existing production
cluster. It creates a test network, two disks and two machines via vx.
The AWS observer itself needs only read access to DescribeInstances and
never invokes a stop or termination API.

Run from a controller outside the five Nitro worker instances. Set up
noninteractive SSH aliases pg1 through pg5 with the same names and private
addresses in the Virtax node list. Each must run the same twin build with
a genuinely shared storage pool. Start with no customer workloads. The
operator needs vx access, AWS CLI credentials for the lab region, and
permission to inspect worker journals, board serials and KVM descriptors
via sudo on these dedicated hosts. Use a separate lab fault controller.

The clients stay on pg5. The database starts on pg1. When the observer
reports it is armed, the separate fault controller has up to five minutes
to produce the requested loss of that indicated primary. Repeat for pg2
and pg3 after the next standby becomes ready. A stopped or rebooted
instance does not qualify. Each earlier instance must still be terminated
at the end. In this mode elapsed_ms starts when the observer detects the
EC2 state transition, so it does not measure the complete client outage.
Keep chain.json even on failure. Verify with:

```sh
python3 -c 'import json; from experiments.pg_chain.verify import audit; audit(json.load(open("chain.json")))'
```

The local observer unit tests use mocked EC2 state only. They provide no
evidence of permanent instance loss. The hosted workflow never uses AWS.

## Continuous traffic and evidence replay

The hosted chain now uses `--loaded`. Alongside the 16 connections with
transactions held open, 16 more psql connections issue unthrottled,
single-statement inserts with a 1 KiB value, one commit per row. Each runs
one process with a session-local token. No driver retry or reconnect loop
is provided. This is a write workload with distinct keys per writer.
It does not establish a maximum sustainable throughput.

Before every cut, measure five seconds of progress on every stream.
After the new owner is active, take another baseline and require every
stream to advance again. The clients send throughout the cut. The test
allows a stall during recovery. After input stops and queues drain, record
each returned sequence number, PostgreSQL PID, TCP port and token. Require
an exact match with every group of rows after PostgreSQL restarts, including
the expected payloads, contiguous keys and total count. A dropped, extra
or out-of-order acknowledgement fails the replay. The control on stock
Virtax allows a second to drain packets, then requires zero additional
receipts over 15 seconds and no completion of the held transactions.

Extract the workflow's chain artifact into a directory and run

```sh
python3 -m experiments.pg_chain.verify ./chain --environment namespaces
```

On the independent lab described above, run

```sh
python3 -m experiments.pg_chain.run --observe-ec2 --loaded
python3 -m experiments.pg_chain.verify . --environment ec2
```

EC2 verification additionally requires five distinct worker kernel boot IDs
and five distinct instances. At the end DescribeInstances must show the
first three terminated and both remaining instances running. This checks
instance loss. It cannot establish physical chassis placement or distinguish
a graceful shutdown from an abrupt power cut. Preserve separate provider
fault records showing how termination was initiated. The observer only reads
state. Keep the lab isolated and remove its disposable resources afterwards.

## Comparing replication pacing

The [worker patch](pacing.patch) is separate from the shared-kernel name
change. Apply it to the pinned twin source in [build](build). The worker
reads `NINE_STANDBY_PACING=adaptive` when it starts standing by. Without
that setting the existing 40 ms cycle remains. With it, the primary sleeps
after a successful round for the smoothed cost of a hold, between 2 and
40 ms. Each new cost contributes one quarter of the estimate, capped at
40 ms before averaging. Slow copies leave more running time for the guest.
The patch leaves the acknowledgement gate, disk log positions, cluster
ownership decisions and failure thresholds intact. This trades more
frequent replication for less waiting on short request/response exchanges.

Each job provisions one independent lab. In odd trials the three successive
primaries use adaptive, fixed, adaptive. Even trials reverse this order.
The journal must confirm the selected setting. Accept the comparison only
if all five runner kernel IDs and guest boots are distinct and every SQL
audit passes. These are separate tests. There is no inter-runner failover.

Run `python3 -m experiments.pg_chain.pace trials` after extracting artifacts
into `trials/chain-1` through `trials/chain-5`. For each metric, take the
median per mode on each runner and divide adaptive by fixed. Report the
median of those five ratios. Counters bracket the two receipt samples and
include the time to read the first sample. CPU covers both worker cgroups,
including the VMM and storage processes. Bytes count transmitted traffic
on both worker interfaces including guest and control traffic. They are
proxies for total cost, not isolated replication counters. Report absolute
rates alongside per-write values. These short windows cannot establish
long-run saturation, idle cost, or performance on a WAN.
