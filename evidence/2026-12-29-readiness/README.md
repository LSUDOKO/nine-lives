# Six guests checked on every forward handoff

[Workflow 52516177864](https://github.com/LSUDOKO/nine-lives/actions/runs/52516177864) ran [this trial](https://github.com/LSUDOKO/nine-lives/blob/5db06cc01c981f4f48491e0145dbe6de7156c0a6/prove/renew) on Ubuntu 26.04 hosted runners. Each job ran one canary and five followers. All twelve initial handoffs passed the boot ID, TCP service and synced file checks. Both jobs subsequently exercised broken-build fallback.

| Job and raw data | Guests | Median pause | Max pause | Median verified ready | Max verified ready |
|---|---:|---:|---:|---:|---:|
| [Same source, stripped build](renew.json) | 6 | 38.19 ms | 58.09 ms | 379.74 ms | 732.73 ms |
| [Patched 0.1.23 to patched 0.1.25](upgrade.json) | 6 | 23.83 ms | **1,245.85 ms** | 355.32 ms | **1,414.37 ms** |

The upgrade's first guest took 1.414 seconds through verification. A 1,000 ms readiness budget would have stopped before guest two. The actual trial allowed 5,000 ms for standstill and 10,000 ms through verification. The cross-version job also went back and forward again. Only the initial forward pass records readiness.

The host timer includes CLI and guest exec overhead, a service query, a temporary 4 KiB write with fdatasync and readback, and identity checks. It excludes the before-probe. It measures when the operator confirmed health. External clients may have recovered earlier or later. Standstills are sorted independently, so never pair them by index with the machine IDs. Six guests on one runner per job cannot establish tail percentiles or explain the outlier.

## Provenance

The JSON files are unchanged extracts. SHA-256 below applies to each original GitHub artifact ZIP.

- [Renewal job](https://github.com/LSUDOKO/nine-lives/actions/runs/52516177864/job/162474013141), artifact 18143440738, `dc07024afc09fca7b1936d97919ab33cce43fad55151727182d7088e7ec7d432`
- [Upgrade job](https://github.com/LSUDOKO/nine-lives/actions/runs/52516177864/job/162474013112), artifact 18143645211, `d2d6dde0f6f9e1f7283daa9d538ce1ec45daea41d7aee6f56b4cd51adbf20d29`

## Where the rollout stops

Run `python3 -m unittest discover -s tests -p test_rollout_matrix.py`. The [matrix](../../tests/test_rollout_matrix.py) exercises the real CLI loop with simulated handoffs, guest probes and time. It enumerates 343 three-guest plans over seven outcomes per guest. It checks the exact prefix signalled, including equality at both budgets and a one-unit overrun. This checks the operator's stop rule within the listed cases. It does not explore concurrent kernel interleavings or prove VMM correctness.
