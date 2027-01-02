# Three servers lost while the links between them damage packets

The [PostgreSQL chain](../2027-01-02-encoding) again, with one thing more: **on the link of every database server one bit is flipped in one of 200 packets, both ways, from before the database starts until the end** (`netem corrupt 0.5%`). That is the traffic by which one server stands by for another, the guests' own, and what each worker says to the cluster.

| Ten trials, in two runs | |
| --- | ---: |
| Servers lost for good | 30 of 30 survived |
| Transactions held open across a loss, committed on their first connections | **480 of 480** |
| Rows written meanwhile by 16 more sessions, each with its receipt at the client | **274,196 of 274,196** |
| Damaged TCP segments that the servers had thrown away, by each one's last count | 11,621 |
| Slowest group of 16 held commits, from the loss on | 5.04 s |

After the third loss each trial ran `pg_amcheck` over every heap and index, stopped PostgreSQL, checked every page's checksum, started it again, and compared all wallets, payments and receipts.

**What it shows.** What the second server lays down is what the first one sent, though the line between them is bad. The kernel's count of refused segments is there so that nobody has to believe that the damage was real: a trial without any fails.

**What it does not show.** Damage in memory, on a disk, or by a processor that computes wrong. TCP's checksum finds every single flipped bit, and not every possible damage. The five servers are network namespaces on one runner, with one kernel and one pool under them, as in the other trials of this chain.

Runs: [first](https://github.com/LSUDOKO/nine-lives/actions/runs/53319613117), [second](https://github.com/LSUDOKO/nine-lives/actions/runs/53319821721). To check the archived data again:

```sh
for n in 1 2 3 4 5 6 7 8 9 10; do
  python3 -m experiments.pg_chain.verify "evidence/2027-01-02-damaged-links/trial-$n" --environment namespaces
done
```
