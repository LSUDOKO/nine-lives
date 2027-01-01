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
    if hints == "stage":
        modes = ("hinted", "stage2", "stage4")
    if hints == "order":
        modes = ("duo", "stage2", "ordered")
    if hints in ("service", "stripes", "transport"):
        modes = ("default", "nodelay", "isolated") if hints == "service" else ("nodelay", "split2", "split4")
    if hints == "transport":
        modes = ("tcp-stock", "tcp-40", "tcp-20")
    if hints == "sweep":
        modes = ("demand", "forward", "reverse")
    if hints == "lanes":
        modes = ("demand", "forward", "twin")
    if hints == "feedback":
        modes = ("demand", "forward", "adaptive")
    rng = random.Random(52)
    return [(action, mode) for _ in range(10) for action in rng.sample(["renew", "kill"], 2)
            for mode in rng.sample(modes, 3)]


def sweep_order(order, mode):
    # Reverse 512 KiB blocks, preserving ascending runs within each block.
    if mode in ("forward","twin"):
        return order
    if mode != "reverse" or len(order) != 65536:
        raise ValueError("invalid sweep")
    return b"".join(order[i:i+256] for i in range(65536-256, -1, -256))


def lead_pages(rows, action):
    """Explore two leads twice per action, then minimize recent worst delay."""
    peaks = {0: [], 1024: [], 4096: []}
    for row in rows:
        if row["action"] == action and row["mode"] in ("adaptive", "forward"):
            lead = row["lead"] if row["mode"] == "adaptive" else 0
            peaks[lead].append(max(scheduled(row)[0]))
    for lead in (1024, 4096, 1024, 4096):
        if len(peaks[lead]) < 2:
            return lead
    return min((lead for lead in peaks if peaks[lead]),
               key=lambda lead: (max(peaks[lead][-3:]), lead))


def rotated(order, pages):
    if len(order) != 65536 or pages not in (0, 1024, 4096):
        raise ValueError("invalid guest scan lead")
    return order[2*pages:] + order[:2*pages]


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
    fixed = "period_ns" in rows[0]
    if hints in ("sweep", "feedback", "lanes") and not fixed:
        raise ValueError("direction trial requires fixed arrivals")
    result = {}
    traffic = {}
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
        if mode == "adaptive" and row["lead"] != lead_pages(rows[:i], action):
            raise ValueError("adaptive choice inconsistent with earlier replies")
        count = row["prefault_bytes"]
        if (type(count) is not int or count % 4096 or not 0 <= count <= 256 << 20
                or (count == 0) != (mode == "demand")):
            raise ValueError(f"invalid coverage {i}")
        if mode in ("twin", "adaptive", "forward", "reverse", "hinted", "early", "duo", "stage2", "stage4", "ordered") and count != 128 << 20:
            raise ValueError("incomplete hinted mapping")
        if hints in ("service", "stripes", "transport"):
            if not fixed or count != 128 << 20:
                raise ValueError("service trial needs fixed rate and identical coverage")
            check_service(row)
            if hints == "transport":
                original = rows[0]["default_us"]
                expected = {"tcp-stock": original, "tcp-40": [40000, 8000], "tcp-20": [20000, 8000]}
                if (len(original) != 2 or any(type(n) is not int or n <= 0 for n in original)
                        or row["default_us"] != original or row["timers_us"] != expected[mode]):
                    raise ValueError("wrong socket timer settings")
        if hints in ("stage", "order"):
            if not fixed:
                raise ValueError("staging requires fixed arrivals")
            check_stage(row)
        samples = row["samples"]
        seq += len(samples)
        confirm = row["confirmed_ns"]
        if (not samples or seq != row["last"] or samples[0][0] >= confirm
                or samples[-1][0] < confirm or row["end_ns"] < confirm + 10**9):
            raise ValueError(f"missing replies or short window {i}")
        key = action + "/" + mode
        if fixed or "period_ns" in row:
            if not fixed or row.get("period_ns") != 20_000_000 or type(row["period_ns"]) is not int:
                raise ValueError("mixed or invalid arrival schedule")
            delays, lag, peak = scheduled(row)
            result.setdefault(key, []).append(max(delays) / 1e6)
            totals = traffic.setdefault(key, dict(requests=0, late=0, max_lag_ms=0, max_inflight=0))
            totals["requests"] += len(delays)
            totals["late"] += sum(d >= 100_000_000 for d in delays)
            totals["max_lag_ms"] = max(totals["max_lag_ms"], lag / 1e6)
            totals["max_inflight"] = max(totals["max_inflight"], peak)
            continue
        end = 0
        for at, elapsed in samples:
            if type(at) is not int or type(elapsed) is not int or at < end or elapsed <= 0:
                raise ValueError("invalid client clock")
            end = at + elapsed
        if end > row["end_ns"]:
            raise ValueError("reply beyond window")
        result.setdefault(action + "/" + mode, []).append(max(t for _, t in samples) / 1e6)
    return {key: dict(median_peak_ms=statistics.median(values), worst_ms=max(values),
                      windows_over_100_ms=sum(v > 100 for v in values), **traffic.get(key, {})) for key, values in result.items()}


def check_service(row):
    start = row["server_retrans_start"]
    if (len(row["service"]) != len(row["samples"])
            or any(type(n) is not int or n < 0 for n in (start, row["client_retrans"]))):
        raise ValueError("missing service counters")
    for wall, cpu, tx in row["service"]:
        if (any(type(n) is not int for n in (wall, cpu, tx))
                or wall <= 0 or cpu < 0 or tx < start):
            raise ValueError("invalid service counters")
        start = tx


def check_order(order, bitmap):
    import struct
    if len(order) != 65536 or set(struct.unpack("<32768H", order)) != {i for i, b in enumerate(bitmap) if b}:
        raise ValueError("guest order differs from bitmap")


def check_stage(row):
    counts = row["host_populated"], row["host_failed"]
    if (any(type(n) is not int or n < 0 or n % 4096 for n in counts)
            or sum(counts) != (0 if row["mode"] in ("hinted", "duo") else 128 << 20)):
        raise ValueError("invalid host mapping coverage")


def scheduled(row):
    """Recover planned arrival times without trusting a reported summary."""
    from collections import deque
    period = row["period_ns"]
    confirm, end = row["confirmed_ns"], row["end_ns"]
    if (type(confirm) is not int or type(end) is not int or confirm <= 0
            or len(row["samples"]) != (confirm + 10**9 + period - 1) // period):
        raise ValueError("incomplete fixed-rate window")
    outstanding = deque()
    delays = []
    peak = lag = previous = received = 0
    for i, (sent, elapsed) in enumerate(row["samples"]):
        due = i * period
        if (type(sent) is not int or type(elapsed) is not int or sent < max(due, previous)
                or elapsed <= 0 or not received <= sent + elapsed <= end):
            raise ValueError("invalid scheduled reply")
        previous, received = sent, sent + elapsed
        while outstanding and outstanding[0] <= sent:
            outstanding.popleft()
        outstanding.append(received)
        peak = max(peak, len(outstanding))
        lag = max(lag, sent - due)
        delays.append(received - due)
    return delays, lag, peak


def hint_path(server):
    matches = [p.with_suffix(".hinted") for p in Path(RUN).glob("*.lives")
               if json.loads(p.read_text())["machine"] == server]
    if len(matches) != 1:
        raise RuntimeError("expected one guest journal")
    return matches[0]


def live(heavy=False, hints=False, fixed=False):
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
            if hints in ("service", "stripes", "transport"):
                prefix += "\nSERVICE_PROFILE = True\n"
            if hints == "lanes":
                prefix += "\nIMMEDIATE_REPLIES = True\n"
            if hints == "stripes":
                import base64
                lib = Path(temp) / "scan.so"
                subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-nostdlib",
                                PROGRAM.with_name("scan.c"), "-o", lib], check=True)
                prefix += PROGRAM.with_name("stripes.py").read_text()
                prefix += f"\nSCAN = {base64.b64encode(lib.read_bytes())!r}\n"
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
        if hints in ("order", "sweep", "feedback", "lanes"):
            order = bytes.fromhex(vx("machine", "exec", server, "--", "cat", "/tmp/checked-order"))
            check_order(order, bitmap)
        base_marker = hint_path(server)
    output = Path("roundtrip.json")
    tool = ROOT / "ninelives"
    build = 0
    options = ["fixed"] if fixed else []
    if hints in ("service", "stripes", "transport"):
        options.append(json.dumps([mode for _, mode in plan(heavy, hints)]))
    with subprocess.Popen(["vx", "machine", "exec", observer, "--", "python3", "-c",
                           PROGRAM.read_text(), address, str(len(plan(heavy, hints))), *options], text=True,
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
                mapping = "duo" if hints in ("service", "stripes", "transport") else mode
                if mode in ("twin", "adaptive", "forward", "reverse"):
                    lead = lead_pages(rows, action) if mode == "adaptive" else 0
                    marker = base_marker.with_suffix(".twin" if mode=="twin" else ".sweep")
                    with marker.open("xb") as dst:
                        dst.write(rotated(order, lead) if mode == "adaptive" else sweep_order(order, mode))
                elif mapping in ("hinted", "early", "duo", "stage2", "stage4", "ordered"):
                    marker = base_marker.with_suffix("." + mapping)
                    with marker.open("xb") as dst:
                        dst.write(order if mode == "ordered" else bitmap)
                elif mode != "demand":
                    policy(Path(RUN), server, mode)
                try:
                    subprocess.run([tool, action, server], check=True, timeout=30)
                    vx("machine", "exec", observer, "--", "touch", f"/tmp/recovered-{i}")
                    sample = json.loads(client.stdout.readline())
                    if mode == "adaptive":
                        sample["lead"] = lead
                    if ("period_ns" in sample) != fixed:
                        raise RuntimeError("observer used the wrong arrival mode")
                finally:
                    if mapping in ("twin", "adaptive", "forward", "reverse", "hinted", "early", "duo", "stage2", "stage4", "ordered"):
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
                if hints in ("stage", "order"):
                    sample.update(host_populated=after["host_populated"], host_failed=after["host_failed"])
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
    parser.add_argument("--fixed-rate", action="store_true")
    parser.add_argument("--stage", action="store_true")
    parser.add_argument("--order", action="store_true")
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument("--lanes", action="store_true")
    profile.add_argument("--feedback", action="store_true")
    profile.add_argument("--sweep", action="store_true")
    profile.add_argument("--service", action="store_true")
    profile.add_argument("--transport", action="store_true")
    profile.add_argument("--stripes", action="store_true")
    args = parser.parse_args()
    if (args.lanes or args.feedback or args.sweep or args.service or args.stripes or args.transport) and (not args.live or not args.heavy or not args.fixed_rate or args.stage or args.order or args.hints or args.schedule):
        parser.error("a service or sweep trial requires --live --heavy --fixed-rate without other policies")
    if (args.stage or args.order) and (args.stage == args.order or not args.live or not args.heavy or not args.fixed_rate or args.hints or args.schedule):
        parser.error("--stage or --order requires --live --heavy --fixed-rate without other hint policies")
    hints = "lanes" if args.lanes else "feedback" if args.feedback else "sweep" if args.sweep else "order" if args.order else "stage" if args.stage else "schedule" if args.schedule else args.hints
    data = live(args.heavy, "transport" if args.transport else "stripes" if args.stripes else "service" if args.service else hints, args.fixed_rate) if args.live else json.loads(args.verify.read_text())
    print(json.dumps(verify(data), indent=2))
    if data.get("hints") in ("stage", "order") and any(row["host_failed"] for row in data["rows"]):
        raise SystemExit("host advice failed on some ranges, inspect fallback counters")
