"""Randomized crossover on one guest. Both arms kill the same monitor build."""
import argparse
import json
import os
import platform
import random
import statistics
import subprocess
import time
from pathlib import Path

if __package__:
    from .first_touch import READ, ROOT
else:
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


def verify(report):
    """Reject broken controls, skipped treatment, and reordered or partial trials."""
    rows = report["rows"]
    warm = report["warmup"]
    if (len(rows) != 40 or report["seed"] != 47 or not warm["boot"]
            or warm["seq"] != 1 or warm["pages"] != 32768):
        raise ValueError("missing warmup or pairs")
    rng = random.Random(report["seed"])
    order = [mode for _ in range(20) for mode in rng.sample(["demand", "prefault"], 2)]
    for n, (mode, row) in enumerate(zip(order, rows), 2):
        if (row["seq"] != n or row["life"] != n or row["boot"] != warm["boot"]
                or row["mode"] != mode or row["pages"] != 32768):
            raise ValueError(f"invalid guest identity or order at life {n}")
        if any(type(row[k]) is not int or row[k] < 1
               for k in ("first_ns", "second_ns", "total_ns", "standstill_us")):
            raise ValueError(f"invalid timing at life {n}")
        count = row["prefault_bytes"]
        if (type(count) is not int or count % 4096 or not 0 <= count <= 256 << 20
                or (count > 0) != (mode == "prefault")):
            raise ValueError(f"missing or unexpected KVM prefault at life {n}")
    actual = summary(rows)
    if report["summary"] != actual:
        raise ValueError("timings disagree with summary")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, help="audit a recorded run without a VM")
    args = parser.parse_args()
    if args.verify:
        print(json.dumps(verify(json.loads(args.verify.read_text())), indent=2))
        return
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
    print(verify(report))


if __name__ == "__main__":
    main()
