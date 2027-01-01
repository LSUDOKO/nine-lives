#!/usr/bin/env python3
"""Measure the first two sweeps of the same guest working set after recovery."""
import argparse
import json
import os
import random
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "prove"))
from lab import lives, made, vx

READ = """import socket
with socket.create_connection(("127.0.0.1",7501),20) as conn:
    print(conn.makefile().readline().strip())
"""


def summarize(rows):
    if not rows or len(rows) % 2:
        raise ValueError("incomplete pairs")
    deltas = []
    for i in range(0, len(rows), 2):
        pair = {r["mode"]: r for r in rows[i:i+2]}
        if set(pair) != {"kill", "control"}:
            raise ValueError("missing control or kill")
        deltas.append(pair["kill"]["first_ns"] - pair["control"]["first_ns"])
    for seq, row in enumerate(rows, 2):  # sweep 1 is warmup
        if (row["seq"] != seq or row["boot"] != rows[0]["boot"] or row["pages"] != 32768
                or min(row["first_ns"], row["second_ns"]) <= 0):
            raise ValueError("guest changed or bad sample")
    summary = {"median_paired_first_delta_ms": statistics.median(deltas) / 1e6}
    for mode in ("control", "kill"):
        for key in ("first", "second"):
            ms = [r[key + "_ns"] / 1e6 for r in rows if r["mode"] == mode]
            summary[f"{mode}_{key}_ms"] = dict(median=statistics.median(ms), maximum=max(ms))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=int, default=20, choices=range(1, 101), metavar="1..100")
    parser.add_argument("--out", type=Path, default=Path("first-touch.json"))
    args = parser.parse_args()
    name = f"pages-{os.getpid()}"
    disk = made("disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", name)
    vx("disk", "wait", disk)
    guest = made("machine", "create", disk, "--name", name, "--cpus", "2", "--memory", "512M",
                 "--wait", "--", "python3", "-c", Path(__file__).with_name("pages.py").read_text())
    print(f"Guest {guest}. Remove after inspection with vx machine remove {guest} --disks all", flush=True)
    time.sleep(2)
    def read():
        return json.loads(vx("machine", "exec", guest, "--", "python3", "-c", READ))
    warmup = read()
    rows = []
    report = dict(guest=guest, warmup=warmup, rows=rows, seed=29, pairs=args.pairs)
    args.out.write_text(json.dumps(report))
    rng = random.Random(report["seed"])
    for _ in range(args.pairs):
        for mode in rng.sample(["kill", "control"], 2):
            before = lives(guest)
            if mode == "kill":
                subprocess.run([ROOT / "ninelives", "kill", guest], check=True, timeout=30)
            time.sleep(0.1)
            row = read()
            after = lives(guest)
            if after["life"] != before["life"] + int(mode == "kill") or row["boot"] != warmup["boot"]:
                raise RuntimeError("unexpected monitor transition or guest reboot")
            if mode == "kill":
                death = after["deaths"][-1]
                if death["pid"] != before["monitor"] or death["renewed"] or death["failed"]:
                    raise RuntimeError("unexpected recovery")
                row["standstill_us"] = death["standstill_us"]
            rows.append(dict(row, mode=mode, life=after["life"]))
            args.out.write_text(json.dumps(report))
    report["summary"] = summarize(rows)
    args.out.write_text(json.dumps(report, indent=2))
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
