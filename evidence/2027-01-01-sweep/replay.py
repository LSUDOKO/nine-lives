"""Recompute latency from client deadlines and retain rejected runs."""
from pathlib import Path
import gzip
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from benchmarks.roundtrip import verify, scheduled


def audit(run, host, failed_index=None):
    path = HERE / str(run) / f"sweep-{host}.json.gz"
    report = json.loads(gzip.decompress(path.read_bytes()))
    if report["hints"] != "sweep" or not report["heavy"]:
        raise ValueError("wrong workload")
    rows = report["rows"]
    if failed_index is not None:
        incomplete = [r["index"] for r in rows if r["mode"] != "demand"
                      and r["prefault_bytes"] != 128 << 20]
        if len(rows) != 60 or incomplete != [failed_index]:
            raise ValueError("coverage failure changed")
        try:
            verify(report)
        except ValueError as error:
            if str(error) != "incomplete hinted mapping":
                raise
            print(run, host, "REJECTED at window", failed_index)
            return
        raise ValueError("partial coverage was accepted")

    verify(report)
    for mode in ("demand", "forward", "reverse"):
        windows = [r for r in rows if r["mode"] == mode]
        delays = [ns for r in windows for ns in scheduled(r)[0]]
        misses = sum(n >= 100_000_000 for n in delays)
        pause = max(r["pause_us"] for r in windows)
        print(run, host, mode, f"{misses}/{len(delays)} late",
              f"worst {max(delays)/1e6:.3f} ms, monitor {pause/1000:.3f} ms")


if __name__ == "__main__":
    for host, index in enumerate([17, 37], 1):
        audit(53132861353, host, index)
        audit(53133042127, host)
        audit(53133678184, host)
