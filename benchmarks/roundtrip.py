"""Measure persistent TCP round trips on a separate VM during live maintenance."""
import argparse
import hashlib
import json
import os
import platform
import random
import statistics
import subprocess
import tempfile
import threading
import time
from pathlib import Path

if __package__:
    from .first_touch import ROOT
    from .prefault import policy
else:
    from first_touch import ROOT
    from prefault import policy
from lab import RUN, lives, pair, vx

PROGRAM = Path(__file__).with_name("roundtrip_guest.py")
MODES = ("demand", "on", "overlap")


def plan(heavy=False, hints=False):
    modes = ("demand", "balanced", "overlap") if heavy else MODES
    if hints:
        modes = ("balanced", "overlap", "hinted")
    if hints == "schedule":
        modes = ("duo", "early", "hinted")
    rng = random.Random(52)
    return [(action, mode) for _ in range(10) for action in rng.sample(["renew", "kill"], 2)
            for mode in rng.sample(modes, 3)]


def verify(report):
    rows = report["rows"]
    heavy = report.get("heavy", False)
    hints = report.get("hints", False)
    if hints and not heavy:
        raise ValueError("hints require load")
    previous = report.get("start")
    if (len(rows) != len(plan(heavy, hints)) or not report["server"] or not report["observer"]
            or report["server"] == report["observer"] or len(set(report["builds"])) != 2):
        raise ValueError("incomplete run or missing control")
    identity = rows[0]["identity"]
    if len(identity) != 3 or not all(identity) or identity[2] != 32768:
        raise ValueError("missing identity or wrong working set")
    seq, build = 1, 0
    result = {}
    for i, (row, (action, mode)) in enumerate(zip(rows, plan(heavy, hints))):
        build ^= int(action == "renew")
        if (row["index"] != i or row["identity"] != identity or row["life"] != i+2
                or (row["action"], row["mode"], row["build"]) != (action, mode, build)
                or row["pause_us"] <= 0):
            raise ValueError(f"invalid transition {i}")
        if heavy:
            current = row["progress"]
            if (len(previous) != 3 or len(current) != 3 or
                    any(type(a) is not int or type(b) is not int or not 0 < a < b
                        for a, b in zip(previous, current))):
                raise ValueError(f"stalled workload {i}")
            previous = current
        count = row["prefault_bytes"]
        if (type(count) is not int or count % 4096 or not 0 <= count <= 256 << 20
                or (count == 0) != (mode == "demand")):
            raise ValueError(f"invalid coverage {i}")
        if mode in ("hinted", "early", "duo") and count != 128 << 20:
            raise ValueError("incomplete hinted mapping")
        samples = row["samples"]
        seq += len(samples)
        confirm = row["confirmed_ns"]
        if (not samples or seq != row["last"] or samples[0][0] >= confirm
                or samples[-1][0] < confirm or row["end_ns"] < confirm + 10**9):
            raise ValueError(f"missing replies or short window {i}")
        end = 0
        for at, elapsed in samples:
            if type(at) is not int or type(elapsed) is not int or at < end or elapsed <= 0:
                raise ValueError("invalid client clock")
            end = at + elapsed
        if end > row["end_ns"]:
            raise ValueError("reply beyond window")
        result.setdefault(action + "/" + mode, []).append(max(t for _, t in samples) / 1e6)
    return {key: dict(median_peak_ms=statistics.median(values), worst_ms=max(values),
                      windows_over_100_ms=sum(v > 100 for v in values)) for key, values in result.items()}


def hint_path(server):
    matches = [p.with_suffix(".hinted") for p in Path(RUN).glob("*.lives")
               if json.loads(p.read_text())["machine"] == server]
    if len(matches) != 1:
        raise RuntimeError("expected one guest journal")
    return matches[0]


def live(heavy=False, hints=False):
    if hints and not heavy:
        raise ValueError("hints require load")
    files = [ROOT / "out" / name for name in ("virtax-vmm", "virtax-vmm.new")]
    hashes = [hashlib.sha256(path.read_bytes()).hexdigest() for path in files]
    if hashes[0] == hashes[1]:
        raise RuntimeError("need distinct binaries")
    with tempfile.TemporaryDirectory() as temp:
        source = PROGRAM
        if heavy:
            source = Path(temp) / "loaded.py"
            prefix = PROGRAM.with_name("hot26.py").read_text() if hints else ""
            source.write_text(prefix + "\n" + PROGRAM.with_name("pressure.py").read_text() + "\n" + PROGRAM.read_text())
        server, _, observer, address, _ = pair(f"rtt-{os.getpid()}", "--most-cpus", "8",
                                              cpus=4, memory="256M", program=source)

    def progress():
        return json.loads(vx("machine", "exec", server, "--", "cat", "/tmp/progress"))

    time.sleep(2)
    rows = []
    report = dict(server=server, observer=observer, builds=hashes, kernel=platform.release(), rows=rows)
    if heavy:
        report.update(heavy=True, start=progress())
    if hints:
        report["hints"] = hints
        bitmap = bytes.fromhex(vx("machine", "exec", server, "--", "cat", "/tmp/checked-pages"))
        if len(bitmap) != 65536 or max(bitmap) > 1 or sum(bitmap) != 32768:
            raise ValueError("invalid guest hint")
        base_marker = hint_path(server)
    output = Path("roundtrip.json")
    tool = ROOT / "ninelives"
    build = 0
    with subprocess.Popen(["vx", "machine", "exec", observer, "--", "python3", "-c",
                           PROGRAM.read_text(), address, str(len(plan(heavy, hints)))], text=True,
                          stdout=subprocess.PIPE) as client:
        timeout = threading.Timer(600, client.kill)
        timeout.start()
        try:
            for i, (action, mode) in enumerate(plan(heavy, hints)):
                if json.loads(client.stdout.readline()) != ["ready", i]:
                    raise RuntimeError("observer out of order")
                before = lives(server)
                if action == "renew":
                    build ^= 1
                    subprocess.run([tool, "install", files[build]], check=True, timeout=30)
                if mode in ("hinted", "early", "duo"):
                    marker = base_marker.with_suffix("." + mode)
                    with marker.open("xb") as dst:
                        dst.write(bitmap)
                elif mode != "demand":
                    policy(Path(RUN), server, mode)
                try:
                    subprocess.run([tool, action, server], check=True, timeout=30)
                    vx("machine", "exec", observer, "--", "touch", f"/tmp/recovered-{i}")
                    sample = json.loads(client.stdout.readline())
                finally:
                    if mode in ("hinted", "early", "duo"):
                        marker.unlink()
                    elif mode != "demand":
                        policy(Path(RUN), server, "off")
                after = lives(server)
                death = after["deaths"][-1]
                exe = Path("/proc") / str(after["monitor"]) / "exe"
                if (after["life"] != before["life"]+1 or death["pid"] != before["monitor"]
                        or death["failed"] or death["refused"] or death["renewed"] != (action == "renew")
                        or not exe.samefile("/usr/local/bin/virtax-vmm")):
                    raise RuntimeError(f"unexpected handoff at {i}")
                if heavy:
                    sample["progress"] = progress()
                rows.append(dict(sample, action=action, mode=mode, build=build, life=after["life"],
                                 pause_us=death["standstill_us"], prefault_bytes=after["prefault_bytes"]))
                output.write_text(json.dumps(report))
            if client.wait(timeout=20) != 0:
                raise RuntimeError("observer failed")
        finally:
            timeout.cancel()
            if client.poll() is None:
                client.kill()
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", action="store_true")
    group.add_argument("--verify", type=Path)
    parser.add_argument("--heavy", action="store_true")
    parser.add_argument("--hints", action="store_true")
    parser.add_argument("--schedule", action="store_true")
    args = parser.parse_args()
    print(json.dumps(verify(live(args.heavy, "schedule" if args.schedule else args.hints) if args.live else json.loads(args.verify.read_text())), indent=2))
