On a laptop with Python 3, verify the recorded experiments without installing virtax or using root.

```
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
./try --offline
```

This reads the committed JSON, checks both cases where the guest stopped, and recomputes timings for 4,000 events of an earlier run. It never starts a VM.

For the live experiment, use a disposable x86-64 Ubuntu 26.04 server with KVM and passwordless sudo. From the same checkout run `./try`. This installs a single-node virtax cluster if needed, changes host networking during setup and replaces the monitor.

A SQLite writer commits numbered receipts while the demo kills its monitor three times, and then the monitor and its keeper together. Look for the same boot and writer IDs, increasing totals, and a passing integrity check each time. The machine stays up for inspection. The printed cleanup commands remove the demo machine and restore the stock monitor. They leave the cluster installed.
