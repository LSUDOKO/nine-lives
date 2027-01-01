# A crash after the second vote

A primary can disappear after two replicas have accepted a state, before anyone receives the decision. Starting again from the previous slot risks repeating a committed operation. Trusting an arbitrary survivor risks losing it.

## Three execution hosts

In [the three-runner trial](https://github.com/LSUDOKO/nine-lives/actions/runs/53187934872), A and B accepted slot 3. C missed the accept. A killed the KVM monitor with an open VM and cut its local Virtax services without publishing the result. B and C timed out. B started ballot 5, recovered the accepted checkpoint from the intersection of the two majorities, and proposed it again. Both rejected the old ballot. The execution log shows no second execution of slot 3.

| Slot | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| Executor | A | B | A | C | B | C |
| Added | 1 | 101 | 2 | 102 | 3 | 103 |
| Shared word | 1 | 102 | 104 | 206 | 209 | 312 |

Each runner hosts a SQLite acceptor inside stock Virtax 0.1.30. A separate [KVM worker](../experiments/council/step.c) executes a device-free x86 real-mode loop on the host. At HLT we transfer AX, IP and flags for two logical CPUs and a 4 KiB writable page. The code page is checked byte for byte. Each turn recreates the VM. Roles and fault timing are scripted, messages travel via Actions artifacts, and surviving voters retain their temporary databases throughout. This assumes trusted runners, one proposer per ballot and no reboot of either surviving voter. It demonstrates recovery of a bounded computation after process loss. Linux device state, physical power loss and arbitrary SMP guests remain outside the experiment.

## What if both CPUs write at once?

In [a separate two-runner test](https://github.com/LSUDOKO/nine-lives/actions/runs/53188059615), each CPU executed against the same version before seeing the other's result. Priority alternated. Each round had one obsolete read version after the first commit. The loser re-executed against the updated page. Six conflicts, 18 executions, 12 commits and a final word of 642. Both logs agree. This tests lost-update prevention with a single shared page. There is no claim of acceleration or general cache coherence.

## Run the checks

From the repository root on Linux, run `python3 -m experiments.check_quorum` for recorded results and `python3 -m unittest discover -s tests -p test_quorum.py` for all nine majority intersections, competing grants and tampered evidence. The [archive index](../evidence/2027-01-01-quorum/archives.tsv) lists run ID, artifact ID, name and GitHub archive digest. The adjacent gzip files contain extracted reports. Replay checks internal consistency. For independent execution use the Quorum checkpoint, Speculative CPU writes and Voted point recovery workflows on disposable KVM runners only.

`model/check` explores 784 distinct states for [single-slot agreement](../model/Ballot.tla) with three voters and two ballots. Removing adoption produces a counterexample. This is a bounded model of the protocol. It does not model disk failure, guest code or progress.

Earlier runs [53186932092](https://github.com/LSUDOKO/nine-lives/actions/runs/53186932092), 53187415710, 53187496836, 53187546152 and 53187614029 hit device access or group switching failures. Some stranded jobs were cancelled. The worker now inherits a pinned KVM descriptor. [53187316545](https://github.com/LSUDOKO/nine-lives/actions/runs/53187316545) reported dirty bitmap 3 where the original assertion expected 2. We require the data bit and separately compare code bytes.

## A stock Linux recovery point

On a disposable Virtax installation, prepare a single-disk source and three separate Python 3 guests with SQLite and a dedicated persistent block filesystem mounted at /votes on each. Use full machine IDs. Restrict access to the API, guests, recovery point and manifest. Use an isolated network and prevent the original machine from restarting. From the repository root run

```sh
python3 -m experiments.watch arm ./enrollment "$SOURCE" \
  --members "$V0" "$V1" "$V2" --network "$ISOLATED_NET" --target "$WORKER"
python3 -m experiments.watch watch ./enrollment/state.json ./watcher-a --seconds 3600
```

A second controller can use the same manifest with a fresh output path. Each voter can grant one candidate for this source and plan. Any stop, including an intentional one, can trigger recovery. The winner needs a stopped source according to the control plane and two grants. It restores the pre-copied point, so newer writes may be lost. This path needs a working control plane and accessible storage. It has no hardware fence against an isolated live primary, no tolerance for journal rollback and no automatic reassignment after a winner dies. Never re-enroll a lost voter as empty.

[The initial run](https://github.com/LSUDOKO/nine-lives/actions/runs/53187146137) split grants 2–1 and verified the original boot ID and in-memory token on a replacement in 3,067.547 ms. [53187716229](https://github.com/LSUDOKO/nine-lives/actions/runs/53187716229) and [53188204513](https://github.com/LSUDOKO/nine-lives/actions/runs/53188204513) both failed after a forced voter stop. The restarted guest lacked its grants table even with a dedicated volume on the second attempt. One grant never authorized recovery.

[The final run](https://github.com/LSUDOKO/nine-lives/actions/runs/53188715188) used SQLite EXTRA synchronization, closed and flushed the database before acknowledging a grant, and opened existing journals without creation during voting. The reboot test also read the enrollment back from disk. This combination passed once in each scenario. It does not isolate which change fixed the loss.

| Scenario | Grants per controller | Kill to identity check |
|---|---|---:|
| Two concurrent candidates | 1 and 2 | 5,181.200 ms |
| One voter, then a second restarted, then a late contender | 2 and 0 | 6,874.672 ms |

Both trials killed a stock VMM by pidfd on one KVM worker and restored to a different machine on that worker. Timing includes control-plane operations, voter restart in the second row and verification. These are individual observations, not tail latency estimates. This experiment verifies enrollment survival, not reboot after a winning grant.

For installations with a separate hardware management network, the [optional read-only Redfish check](host-loss.md) also requires evidence that the original worker is powered off.
