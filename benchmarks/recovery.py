"""Randomized crossover on one guest. Both arms kill the same monitor build."""
import json
import os
import platform
import random
import statistics
import subprocess
import time
from pathlib import Path

from first_touch import READ, ROOT
from lab import RUN, lives, made, vx


def summary(rows):
    pairs = []
    for i in range(0, len(rows), 2):
        a, b = sorted(rows[i:i+2], key=lambda r: r["mode"])
        if [a["mode"], b["mode"]] != ["demand", "prefault"]:
            raise ValueError("incomplete pair")
        pairs.append((a["total_ns"] - b["total_ns"]) / 1e6)
    result = {"median_saved_ms": statistics.median(pairs), "faster_pairs": sum(x > 0 for x in pairs)}
    for mode in ("demand", "prefault"):
        sample = [r for r in rows if r["mode"] == mode]
        result[mode] = {}
        for key in ("total_ns", "first_ns", "standstill_us"):
            values = [r[key] / (1000 if key.endswith("_us") else 1e6) for r in sample]
            result[mode][key.split("_")[0] + "_ms"] = [statistics.median(values), max(values)]
    return result


def main():
    name = f"recovery-{os.getpid()}"
    disk = made("disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", name)
    vx("disk", "wait", disk)
    vm = made("machine", "create", disk, "--name", name, "--cpus", "4", "--memory", "256M",
              "--wait", "--", "python3", "-c", Path(__file__).with_name("pages.py").read_text())
    print(f"Cleanup: vx machine remove {vm} --disks all", flush=True)
    time.sleep(2)
    def read():
        return json.loads(vx("machine", "exec", vm, "--", "python3", "-c", READ))
    warmup = read()
    marker, = [p.with_suffix(".prefault") for p in Path(RUN).rglob("*.lives")
               if json.loads(p.read_text())["machine"] == vm]
    rows = []
    report = dict(vm=vm, kernel=platform.release(), warmup=warmup, seed=47, rows=rows)
    output = Path("recovery.json")
    rng = random.Random(report["seed"])
    for _ in range(20):
        for mode in rng.sample(["demand", "prefault"], 2):
            time.sleep(0.5)
            before = lives(vm)
            if mode == "prefault":
                marker.touch(exist_ok=False)
            try:
                start = time.monotonic_ns()
                subprocess.run([ROOT / "ninelives", "kill", vm], check=True, timeout=30)
                row = read()
                total = time.monotonic_ns() - start
            finally:
                if mode == "prefault":
                    marker.unlink()
            after = lives(vm)
            death = after["deaths"][-1]
            if (after["life"] != before["life"] + 1 or death["pid"] != before["monitor"]
                    or death["failed"] or death["renewed"] or death["refused"]
                    or row["boot"] != warmup["boot"] or row["seq"] != len(rows)+2):
                raise RuntimeError("invalid recovery")
            rows.append(dict(row, mode=mode, total_ns=total, life=after["life"],
                             standstill_us=death["standstill_us"], prefault_bytes=after["prefault_bytes"]))
            output.write_text(json.dumps(report, indent=2))
            print(rows[-1], flush=True)
    report["summary"] = summary(rows)
    output.write_text(json.dumps(report, indent=2))
    print(report["summary"])


if __name__ == "__main__":
    main()
