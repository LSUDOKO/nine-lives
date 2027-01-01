# Nine Lives cloud handoff

Use GitHub repository LSUDOKO/nine-lives, branch main. The last verified merge in this session was 0af0907, containing PRs #40–44. Check for newer commits and preserve them. No pending merge from that batch.

The project lets a virtax guest survive VMM termination or in-place replacement. The host and keeper must survive. The pinned virtax release is 0.1.25. Start with README.md, docs/transactions.md, evidence/2026-12-29-transfers/README.md and benchmarks/README.md.

Run ./try --offline and python3 -m unittest discover -s tests. The local suite needs loopback TCP. For real VM testing use the existing GitHub Actions KVM workflows. Plain ./try installs software and changes host networking on a disposable worker.

The last live results include 724 SQLite receipts through three kills, a two-VM transaction test and a guarded six-guest upgrade. A 128 MiB sweep after recovery took 249–439 ms in two runs. Investigate before claiming a cause. Preserve the slow cases and failure controls. See [AI-JUDGING.md](AI-JUDGING.md) for the unofficial comparison of 147 public repositories, the scoring method and the engineering updates since scoring. Treat reviewer comments as hypotheses to verify.

The owner values engineering, reproducible experiments, and focused commits and PRs. Ask what to work on next if no task is supplied.
