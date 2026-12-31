"""Enforce a strict per-request latency budget across kills AND renewals."""
import argparse
import json
from pathlib import Path

if __package__:
    from .roundtrip import verify
else:
    from roundtrip import verify


def check(data, mode, limit_ms=100):
    if type(limit_ms) is not int or limit_ms <= 0:
        raise ValueError("expected a positive millisecond limit")
    if data.get("heavy") is not True:
        raise ValueError("expected a heavy workload")
    verify(data)
    limit = limit_ms * 1_000_000
    groups = {}
    for action in ("kill", "renew"):
        trials = [r for r in data["rows"] if (r["action"], r["mode"]) == (action, mode)]
        if len(trials) != 10:
            raise ValueError(f"missing ten {action} windows for {mode}")
        slow = []
        requests = 0
        worst = None
        for row in trials:
            first = row["last"] - len(row["samples"]) + 1
            for number, (offset, elapsed) in enumerate(row["samples"], first):
                requests += 1
                if "period_ns" in row:
                    due = (number - first) * row["period_ns"]
                    elapsed += offset - due
                    offset = due
                sample = dict(window=row["index"], sequence=number, offset_ns=offset,
                              rtt_ns=elapsed, pause_us=row["pause_us"])
                if elapsed >= limit:
                    slow.append(sample)
                if worst is None or elapsed > worst["rtt_ns"]:
                    worst = sample
        groups[action] = dict(requests=requests, worst=worst, misses=len(slow),
                              affected_windows=len({r["window"] for r in slow}), violations=slow)
    return dict(clock="scheduled" if "period_ns" in data["rows"][0] else "sent", mode=mode, strict_limit_ms=limit_ms, actions=groups,
                passed=all(not g["misses"] for g in groups.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--mode", required=True)
    parser.add_argument("--under-ms", type=int, default=100)
    args = parser.parse_args()
    try:
        result = check(json.loads(args.report.read_text()), args.mode, args.under_ms)
    except (OSError, KeyError, TypeError, IndexError, ValueError) as exc:
        parser.error(f"invalid evidence: {exc}")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passed"] else 1)
