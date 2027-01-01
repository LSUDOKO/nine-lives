"""Replay the KVM double-failure and client-delay records from the project root."""
import gzip
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
from benchmarks.service_delay import analyze


def read(name):
    with gzip.open(here / (name + ".json.gz"), "rt") as src:
        return json.load(src)


def dual(target, count):
    report = read(target)
    events = report["kills"]
    if (len(events) != count or report["target"] != target
            or any(e["target"] != target for e in events)):
        raise ValueError("missing or misplaced event")
    if target == "all-three":
        if events[0]["survived"] is not False or not report["broken"] or report["phase"] != "stopped":
            raise ValueError("negative control did not break the connection")
        print(target, "lost as expected")
        return
    checks = report["checks"]
    disk = report["disk"]
    if (len(checks) < 10 or not all(v is True for v in checks.values())
            or report["phase"] != "running" or report["broken"] is not None
            or not report["asked"] or disk["errors"] or disk["wrong"] or not disk["reads"]):
        raise ValueError("continuity check failed")
    previous = 1
    for event in events:
        if (event["survived"] is not True or event["life"] != previous + 1
                or not event["standstill_ms"] > 0 or not event["waited_ms"] > 0):
            raise ValueError("missing or duplicate takeover")
        previous = event["life"]
    print(target, count, report["asked"], disk["writes"], max(e["standstill_ms"] for e in events))


if __name__ == "__main__":
    for name, count in [("drop-keeper", 50), ("drop-spare", 50), ("monitor", 100), ("all-three", 1)]:
        dual(name, count)
    for trial in ("stripes-1", "stripes-2"):
        data = read(trial)
        if data["hints"] != "stripes":
            raise ValueError("wrong trial")
        for label, row in sorted(analyze(data).items()):
            print(trial, label, row["late"], row["requests"], round(row["worst_ms"], 2))
