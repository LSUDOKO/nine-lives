"""Compare scheduled deadlines with server scan durations, without syncing VM clocks."""
import argparse
import json
from pathlib import Path

if __package__:
    from .roundtrip import scheduled, verify
else:
    from roundtrip import scheduled, verify


def analyze(data):
    if data.get("hints") not in ("service", "stripes", "transport"):
        raise ValueError("expected a service profile")
    summary = verify(data)
    for key, group in summary.items():
        windows = [r for r in data["rows"] if r["action"] + "/" + r["mode"] == key]
        peak = 0
        for row in windows:
            delays, _, _ = scheduled(row)
            for i, (delay, sample, metrics) in enumerate(zip(delays, row["samples"], row["service"])):
                wall, cpu, _ = metrics
                if delay > peak:
                    peak = delay
                    group["peak"] = dict(window=row["index"], sequence=row["last"]-len(delays)+1+i,
                                         dispatch_ms=(delay-sample[1])/1e6, scan_ms=wall/1e6,
                                         thread_ms=cpu/1e6, pause_ms=row["pause_us"]/1000)
        group["max_scan_ms"] = max(wall for r in windows for wall, _, _ in r["service"])/1e6
        group["long_scans"] = sum(wall >= 100_000_000 for r in windows for wall, _, _ in r["service"])
        group["server_retrans"] = sum(r["service"][-1][2]-r["server_retrans_start"] for r in windows)
        group["client_retrans"] = sum(r["client_retrans"] for r in windows)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    print(json.dumps(analyze(json.loads(parser.parse_args().report.read_text())), indent=2))
