# What standing by costs, by a clock and as released

2 January 2027, six trials on GitHub's runners, [one run](https://github.com/LSUDOKO/nine-lives/actions/runs/53330191069). In each a machine of one processor and 256 MiB runs three ways: nobody stands by, a worker stands by and each round waits for the clock of 40 ms (`VIRTAX_STANDBY_QUIET_MS=0`), and as released. `both at once` is the client that asks without a pause while the machine computes hashes. The workers are in network namespaces on one runner. [`quiet.py`](../../experiments/pg_chain/quiet.py) made them.
