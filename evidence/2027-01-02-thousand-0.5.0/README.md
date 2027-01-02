# 9,100 of 9,100 deaths survived, on the code of v0.5.0

2 January 2027, [one run](https://github.com/LSUDOKO/nine-lives/actions/runs/53336944525) of `prove.yml` on GitHub's runners, asked for with 1,000 kills a job. The monitor is built from commit `906a4cb`, which is v0.5.0. Every row is one machine that lived through all of its deaths while another asked it questions over one TCP connection: 1,627,000 in all, none lost, repeated or out of order. Times are in milliseconds.

| What was killed | Survived | Standstill, half within | 99 of 100 | Longest | Client's wait, half within | 99 of 100 | Longest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| The monitor | 1,000 of 1,000 | 15.8 | 32.3 | 42.8 | 35.2 | 117.7 | 128.4 |
| One of four at random | 1,000 of 1,000 | 15.3 | 56.8 | 177.2 | 47.5 | 102.9 | 184.3 |
| Each new monitor within 3 ms of having the machine | 1,000 of 1,000 | 17.3 | 42.4 | 52.7 | 62.2 | 127.0 | 211.2 |
| The monitor, by SIGSEGV, SIGBUS, SIGILL or SIGABRT | 1,000 of 1,000 | 17.3 | 50.1 | 223.5 | 31.9 | 104.6 | 240.4 |
| The monitor of a machine with 4 processors and 4 GiB, 1.5 GiB filled | 1,000 of 1,000 | 15.6 | 23.4 | 25.6 | 30.4 | 59.4 | 74.0 |
| Monitor and storage server together | 60 of 60 | 14.5 | 26.8 | 26.8 | 32.1 | 100.2 | 100.2 |
| Monitor and keeper, one right after the other, with the module | 1,000 of 1,000 | 21.4 | 33.9 | 48.3 | 41.5 | 82.1 | 92.1 |
| Both by the kernel in one step, `cgroup.kill`, with the module | 1,000 of 1,000 | 15.9 | 57.5 | 92.5 | 32.7 | 94.9 | 128.0 |
| Both by the out-of-memory killer, with the module | 40 of 40 | 16.3 | 26.2 | 26.2 | 37.6 | 57.7 | 57.7 |
| The monitor, then the keeper at its work, with the module | 1,000 of 1,000 | 28.7 | 81.6 | 92.5 | 62.0 | 141.4 | 161.6 |
| One of four at random, with the module | 1,000 of 1,000 | 19.6 | 64.6 | 79.0 | 61.6 | 133.1 | 153.6 |
| *Control: virtax's own monitor* | 0 of 1 | | | | | | |
| *Control: monitor and keeper, without the module* | 0 of 1 | | | | | | |
