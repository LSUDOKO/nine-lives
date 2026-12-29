"""Compare recovery policies on one VM in randomized blocks, including all pauses."""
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

MODES = ("demand", "prefault", "overlap")


def order(seed):
    rng = random.Random(seed)
    return [m for _ in range(20) for m in rng.sample(MODES, 3)]


def verify(report):
    rows = report["rows"]
    if (len(rows) != 60 or report["action"] not in ("kill", "renew")
            or not report["boot"] or report["seed"] != 49):
        raise ValueError("incomplete trial")
    for n, (mode, row) in enumerate(zip(order(49), rows), 2):
        if (row["mode"] != mode or row["seq"] != n or row["life"] != n
                or row["boot"] != report["boot"] or row["pages"] != 32768
                or row["renewed"] is not (report["action"] == "renew")):
            raise ValueError(f"wrong recovery at life {n}")
        if any(type(row[k]) is not int or row[k] <= 0
               for k in ("first_ns", "second_ns", "standstill_us", "total_ns")):
            raise ValueError(f"bad clock at life {n}")
        count = row["prefault_bytes"]
        if (type(count) is not int or count % 4096 or not 0 <= count <= 256 << 20
                or (count > 0) != (mode != "demand")):
            raise ValueError(f"bad KVM coverage at life {n}")
    result = {}
    for mode in MODES:
        sample = [r for r in rows if r["mode"] == mode]
        result[mode] = {}
        for key in ("standstill_us", "first_ns", "total_ns"):
            ms = [r[key] / (1000 if key.endswith("_us") else 1e6) for r in sample]
            result[mode][key.split("_")[0]+"_ms"] = [statistics.median(ms), max(ms)]
    for key in ("standstill_us", "total_ns"):
        blocks = [{r["mode"]: r[key] for r in rows[i:i+3]} for i in range(0, 60, 3)]
        delta = [b["prefault"] - b["overlap"] for b in blocks]
        result[key] = dict(overlap_wins=sum(d > 0 for d in delta), median_saved=statistics.median(delta))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", type=Path)
    mode.add_argument("--live", choices=("kill", "renew"))
    args = parser.parse_args()
    if args.verify:
        print(json.dumps(verify(json.loads(args.verify.read_text())), indent=2))
        return
    name = f"overlap-{os.getpid()}"
    disk = made("disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", name)
    vx("disk", "wait", disk)
    vm = made("machine", "create", disk, "--name", name, "--cpus", "4", "--most-cpus", "8",
              "--memory", "256M", "--wait", "--", "python3", "-c",
              Path(__file__).with_name("pages.py").read_text())
    print(f"Cleanup: vx machine remove {vm} --disks all", flush=True)
    time.sleep(2)

    def read():
        return json.loads(vx("machine", "exec", vm, "--", "python3", "-c", READ))

    warmup = read()
    path, = [p for p in Path(RUN).glob("*.lives") if json.loads(p.read_text())["machine"] == vm]
    rows = []
    report = dict(vm=vm, action=args.live, kernel=platform.release(), seed=49, boot=warmup["boot"], rows=rows)
    output = Path(f"overlap-{args.live}.json")
    for treatment in order(report["seed"]):
        time.sleep(0.5)
        before = lives(vm)
        marker = path.with_suffix("." + treatment)
        if treatment != "demand":
            marker.touch(exist_ok=False)
        try:
            start = time.monotonic_ns()
            subprocess.run([ROOT / "ninelives", args.live, vm], check=True, timeout=30)
            row = read()
            total = time.monotonic_ns() - start
        finally:
            if treatment != "demand":
                marker.unlink()
        after = lives(vm)
        death = after["deaths"][-1]
        if (after["life"] != before["life"] + 1 or death["pid"] != before["monitor"]
                or death["failed"] or death["refused"] or row["boot"] != report["boot"]):
            raise RuntimeError("unexpected transition")
        rows.append(dict(row, mode=treatment, life=after["life"], total_ns=total,
                         standstill_us=death["standstill_us"], renewed=death["renewed"],
                         prefault_bytes=after["prefault_bytes"]))
        output.write_text(json.dumps(report, indent=2))
        print(rows[-1], flush=True)
    print(json.dumps(verify(report), indent=2))


if __name__ == "__main__":
    main()
