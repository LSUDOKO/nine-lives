# Every process dead, and the machine goes on

[Run 53109849305](https://github.com/LSUDOKO/nine-lives/actions/runs/53109849305) of 1 January 2027, on GitHub's runners with Ubuntu 26.04, at commit
[`611b37a`](https://github.com/LSUDOKO/nine-lives/tree/611b37a). The monitor has patch 0011, and the kernel module of
[`kernel/`](../../kernel) is loaded. `console/` has what each proof printed.

| Proof | What was killed | Survived | Standstill, ms: median, longest |
| --- | --- | ---: | ---: |
| [both](console/both.txt) | The keeper and then the monitor, by two signals | 100 of 100 | 19.197, 127.382 |
| [group](console/group.txt) | Both by the kernel, one write to `cgroup.kill` | 100 of 100 | 13.447, 22.386 |
| [oom](console/oom.txt) | Both by the out-of-memory killer | 40 of 40 | 31.415, 46.54 |
| [torn](console/torn.txt) | The monitor, then the keeper at its work, at times the monitor it had started or the next keeper | 100 of 100 | 19.369, 125.007 |
| [mixed](console/mixed.txt) | One of monitor, keeper, new monitor at its work, new monitor just after | 100 of 100 | 16.004, 75.976 |
| [both, without the module](console/both-without-the-module.txt) | The control: the machine is to end, and does | 0 of 1 | |
| [everything](console/everything.txt) | Every process in every control group of `virtax*.service`, two machines' monitors and keepers with them | 10 of 10 rounds, both machines | 34.269, 48.76 |

How to read it:

- The out-of-memory killer was set off by hand (`echo f > /proc/sysrq-trigger`) with the monitor marked as the first
  to go (`oom_score_adj` 1000). The server was not short of memory.
- In `oom` and `group`, monitor and keeper are in a control group of their own. On a real server they are in the
  worker's, and systemd stops a service when one of its processes is killed for want of memory. That ends the
  worker, which is started again, and not the machine.
- `everything` kills one control group after the other. The ten sweeps took 1.4 to 8.7 ms each.
- Before this, the module was asked alone, with a toy of one processor and no virtax:
  [20 of 20 rounds](https://github.com/LSUDOKO/nine-lives/actions/runs/53107466978).

## What failed

`failed/` has three proofs of [the run before](https://github.com/LSUDOKO/nine-lives/actions/runs/53108126525), at commit `c33a35a`, and one of this run.

- [torn](failed/torn.txt): the machine was lost at the third kill. The proof had killed nine monitors in a row, each
  younger than 250 ms, and a machine is given up at that bound. The proof now aims at the keeper, and says how many of its
  kills met one at work.
- [oom](failed/oom.txt): the log shows the machine going on after each kill up to then, but virtax stopped answering for the
  other machine. I take it to be systemd's stop of the worker, told above; with the two in a group of their own it
  passed.
- [everything](failed/everything.txt): all ten rounds went on, but the worker was not yet back at the ninth, so that round did
  not kill it, and the last questions could not be asked in time. One check said ok with no answer behind it. The proof now waits for
  virtax between its rounds, and that check asks for the answer.
- [upgrade](failed/upgrade.txt), in this run: refused before the first switch, as virtax's connection into the
  machine had timed out under the old monitor, v0.2.0. The cause is not known.
