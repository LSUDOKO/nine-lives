# Virtax 0.1.26 KVM evidence

- [Initial matrix](https://github.com/LSUDOKO/nine-lives/actions/runs/52597318766) lives in `before/`. Its lifecycle report has two failures. [A second run](https://github.com/LSUDOKO/nine-lives/actions/runs/52599792251/job/162762410540) of the same binary produced `before/reproduced.json`.
- [Corrected matrix](https://github.com/LSUDOKO/nine-lives/actions/runs/52600197343) produced the 17 proof reports here. The stock monitor and simultaneous monitor and keeper loss are expected failures of guest continuity.
- [hinted.json](https://github.com/LSUDOKO/nine-lives/actions/runs/52597782311) and [schedule.json](https://github.com/LSUDOKO/nine-lives/actions/runs/52599401191) are separate heavy workload experiments before the correction. Both missed the request deadline.

Run `python3 -m unittest discover -s tests -p test_port26_trace.py` from the repository root. See the [engineering review](../../docs/engineering-review-026.md) for methodology and limitations.
