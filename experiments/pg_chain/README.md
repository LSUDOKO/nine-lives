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
