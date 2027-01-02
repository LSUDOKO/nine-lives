# When the whole server is lost

`ninelives install` keeps a machine on its server. This page is about the next step: a virtax machine that goes on, with its memory, its processes, its disk and its open TCP connections, **after the server it ran on is gone**. It was proved by taking servers away, and it is in the release since v0.5.0, for machines that ask for it.

- The code: patches [0014 to 0022](../patches), which are [the branch `nine-lives-twin` of the fork](https://github.com/LSUDOKO/virtax/compare/nine-lives...nine-lives-twin).
- The proof: [`experiments/lost_server/`](../experiments/lost_server).
- What it showed: [`evidence/2027-01-02-lost-server/`](../evidence/2027-01-02-lost-server).

## What was shown

One machine went through 17 turns in a row, and **17 of 17 were survived**: its server was reset, panicked or cut off 11 times, the server that stood by was reset twice, and virtax's own processes were killed 4 times with the server still up. In all 127,677 answers in order, none wrong, and 127,677 of 127,677 lines on the disk at the end.

| What happens to the server | Survived | The machine is then on | The client waited, at most |
| --- | ---: | --- | ---: |
| Linux reset at once (`sysrq b`) | **5 of 5** | the other server | 4.0 s |
| A kernel panic (`sysrq c`) | **3 of 3** | the other server | 4.0 s |
| Cut from the network for 20 s | **3 of 3** | the other server | 4.0 s |
| virtax's worker and storage server killed | **2 of 2** | the other server | 4.0 s |
| The same, and started again at once | **2 of 2** | the server it was on | 1.1 s |
| The server that stands by reset | **2 of 2** | the server it was on | 2.1 s |

All of it ran on one build of [the branch](https://github.com/LSUDOKO/virtax/tree/nine-lives-twin), before the release, with nobody touching anything in between. v0.5.0 has the same six commits, and two more that came after these turns: [0021](../patches/0021-storage-what-a-lost-worker-wrote-late-is-no-part-of-.patch) mends [a fault](#faults-it-met), and [0022](../patches/0022-worker-a-machine-that-has-nothing-to-send-is-held-le.patch) holds a silent machine less often. [`prove/standby`](../prove/standby) puts the released `virtax-worker` under a running machine and takes it away again, and the next part is what it did on AWS. The losses in [`experiments/pg_chain`](../experiments/pg_chain) ran on a build of the same commits with two more patches for the test, one so that five workers can share a kernel and one that can compress what goes between them. Of the answers, 2,157 came while a server stood by. The others came after the loss, from a machine that had nobody standing by until the next turn. The [earlier series](../evidence/2027-01-02-lost-server) are there too, with the turns that failed and [what was mended](#faults-it-met) for them.

Three AWS servers: two that run machines, and one with virtax's control node, its ingress, its object storage and the client. In the machine a program answers questions over one TCP connection that is never opened again. Each answer is the next number of a count that only its memory has, with a hash over every question before it. Before it answers, it writes the question to a file, synced, and every tenth to an SQLite database.

A turn counts only if all of this holds:

- No answer is wrong, missing or given twice, and the connection is the one from before.
- It is the same process in the same boot of the machine.
- The file and the database hold every answer that was given. They are read from the disk anew, with the page cache dropped, **after the lost server is back** and has done whatever it does on its return.
- `PRAGMA integrity_check` says `ok`.

**The release itself.** The files of v0.5.1 went through 8 losses in a row on AWS, under two machines at once: 28,285 answers and 109,274 commits of PostgreSQL 17, none lost, on their first connections. [What ran](../README.md#the-release-on-aws-8-servers-lost-in-a-row-two-machines-at-once), and [its data](../evidence/2027-01-03-release).

**And one that never came back.** At last the server under the machine was terminated through the EC2 API, with its operating system given no time to shut down, 92 s into a client's run through virtax's ingress. The client waited 4.0 s, and went on over the same connection: 51,000 answers in order, none wrong. All 80,059 lines since the machine's start were right on the disk, as the other server reads it. [What the client saw](../evidence/2027-01-02-lost-server/terminated.json).

**The control.** The same reset under a machine that nobody stood by for: the client's connection was reset, and the machine started cold once its server was back. [Its data](../evidence/2027-01-02-lost-server/plain.json).

The connection also held for a client on a laptop over the open internet, in a reset and in a panic. That laptop's own line was too poor for its times to mean anything. [All of the runs, and which do not count](../evidence/2027-01-02-lost-server).

These are resets, panics, cuts and terminations of EC2 servers. Nobody pulled the plug of a physical one.

## How it works

It is a live move that never ends.

1. A machine with the label `standby=true` is moved with virtax's own `vx machine move`. Where the move would switch, it goes on instead: the machine keeps running on **A**, and **B** stands by.
2. Again and again A holds the machine still, and takes its state and the pages it wrote. While the machine has nothing to send, nobody waits for that, and it is held every 240 ms. Its monitor says so at once when it has given a net something to send. The next round begins then, once the machine ran for three times as long as it was last held still. It asks the storage server for a **mark** in the log of each disk: the place up to which the disk belongs to this round. All of it goes to B.
3. B lays the memory, follows the disks exactly to the marks, and answers.
4. What the machine gave its net to send during the round is **held back until B has answered**. So nobody outside has ever seen an answer that B does not know of.
5. If B hears nothing for 3 s, it asks virtax's cluster log for the machine. If A is not answered for 2 s, it holds the machine still and asks the same log to call the move off. The log puts one first and refuses the other. No clock decides, so two servers never both run the machine.
6. B has the disks from the last mark, writes into a new layer of its own, and runs the machine with virtax's own `prepare` and `restore`. TCP sends again what was lost in between, and the connections go on.

Steps 1, 5 and 6 are virtax's own move, cluster log and restore. What is new is the mark, the round without an end, the hold of the net, and both ends of giving up.

## Use it

On each server that is to run or hold such machines, with the files of the release:

```sh
chmod +x virtax-worker
sudo ./ninelives standby virtax-worker    # running machines go on, both services start again
```

It puts virtax's worker and storage server, which are one program, out of the way and keeps it. `sudo ./ninelives undo` puts it back. Then ask for it machine by machine, and have somebody watch:

```sh
vx machine create ... --label standby=true
./ninelives guard                          # wherever vx runs
```

`guard` has each such machine moved with `vx machine move` when nobody stands by for it. virtax chooses the server. If that one cannot stand by, for it still has virtax's own worker, the others are asked in turn. After a loss it asks at once. Where virtax refuses, as when there is no second server, it asks again after 1, 2, 4 and at last 60 seconds, and says why. It decides nothing about who has the machine: if it is not running, or runs twice, virtax's cluster log is still the judge.

## What it costs

| Two samples on AWS, one processor and 256 MiB | Nobody stands by | By a clock, every 40 ms, as in the first version | **As released** |
| --- | ---: | ---: | ---: |
| One question and its answer, asked without a pause, half within | 0.4 ms | 41.1 ms | 19.0 to 20.4 ms |
| The same, 99 of 100 within | 0.4 to 0.6 ms | 44.1 to 44.6 ms | 30.2 to 31.8 ms |
| The same, asked now and then, half within | 0.9 ms | 14.0 to 14.1 ms | 8.5 ms |
| Computing, while nobody asks | 100% | 83% | 93 to 95% |
| Synced writes of 4 KiB | 100% | 34 to 36% | 41 to 44% |
| Computing, while it is asked without a pause | 100% | 83 to 87% | 60% |
| Answers in those eight seconds | 19,979 to 20,754 | 195 | 383 to 401 |

An answer waits for its round, so a conversation that asks one thing at a time waits each time. Many at once do not wait for each other. The machine is held still for 5 to 11 ms in half of the rounds, and for more where it writes much memory: up to 122 ms in [the first measurement](../evidence/2027-01-02-lost-server/cost.txt). **Much written memory is the worst case**: each page goes over the network before the round ends. A machine that writes over 64 MiB all the time did so about once a second there, and not 1,107 times. [The numbers](../evidence/2027-01-03-release/cost.json).

It is asked for with a label. A machine without the label takes none of this path.

## Faults it met

The proofs found four faults in this change. Each is mended.

| Fault | How it showed | What was wrong |
| --- | --- | --- |
| Blocks of zeros on the disk, later | SQLite said `malformed` two losses after the one that did it | A server that came back trusted its own unsynced copy of a layer that the other had closed meanwhile. It now keeps a synced record of who stood by |
| A disk that nobody could open | `two segments are its Map segment 0` | A worker that came back completed a layer that the other had closed |
| A machine that hears and never speaks | After worker and storage server were killed and came back at once | The hold of the net was lifted, and no net was told of it |
| The next reader refused a disk | `two segments are its Log segment 169` | A worker that is lost and only cut off can still be granted a place for a layer, and write a segment there while the other worker closes that layer. The cluster leaves the place as it is. The sealed one is the layer's, and the late one is now passed by |

The first two and the last have tests in virtax's storage suite that failed before, one of them under its power-loss simulator. The last one was found by chance: a test that had passed in every build until then failed once in CI, on the day of the release. The third is caught by the kind `restart`. Before the disk was read with the cache dropped, the proof did not see the first fault at all: the machine's memory hid it.

## Operating conditions

- **A machine asks for it**, by its label, and is stood by for some seconds after its move is asked for.
- **One loss at a time.** After a loss [`ninelives guard`](#use-it) has the next server stand by, after 2.6 s in the median of 30 losses. Keep it running, and keep three servers, so that there always is a next one.
- Control node, ingress and object storage stay up through the loss: have them on a server of their own.
- A bigger machine that writes more memory is held still for longer in each round. [The guard's trials](../evidence/2027-01-02-guarded) had machines of up to 4 processors and 4 GiB.
- A connection that the machine opens to the outside goes out under its server's own address, and ends with the server. What `vx machine exec` answers is not held back.
- Points are captured again once no server stands by.
- Should the second server be lost for good as well, within the seconds in which it still closes the disk layer that it took over, and the first one was only cut off and wrote on, the disk is refused and not guessed at: two copies of one segment are there, and the cluster's log does not say which is the later.

## Tests

virtax's own tests on the branch, with those that it adds, on the third server:

| Crate | Passed | Failed | Left out, as virtax marks them |
| --- | ---: | ---: | ---: |
| The monitor, `virtax-vmm` | 339 | 0 | 188 |
| The storage server, `virtax-storage` | 698 | 0 | 32 |
| The worker, `virtax-worker` | 1,351 | 1 | 44 |
| The cluster's log, `virtax-cluster` | 699 | 0 | 1 |

The one that failed, of the worker's name server, fails on untouched virtax 0.1.30 on that server too. The branch also mends a thing in v0.4.0: a test of virtax's asks that each signal handler runs on a stack of its own, and one of the keeper's did not. Six tests are new: five of the storage server and one of the cluster's log. What the worker does while it stands by has no unit test: its test is the loss of servers above.

## Run it

[`experiments/lost_server/README.md`](../experiments/lost_server/README.md) says how, with three servers of your own.

## Who did it before

Holding the output until a second server has the state is [Remus](https://www.usenix.org/legacy/event/nsdi08/tech/full_papers/cully/cully.pdf) (Cully et al., NSDI 2008), and QEMU has COLO. Among the entries of this hackathon, [Keepsake](https://github.com/iftikar0016/keepsake) holds answers until a copy has them. What is new here is doing it inside virtax, for its own layered disks and with its own cluster log as the judge.
