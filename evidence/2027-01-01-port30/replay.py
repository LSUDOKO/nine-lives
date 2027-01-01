"""Offline consistency checks for the Virtax 0.1.30 matrix."""
from collections import Counter
import gzip
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
from prove.replay import transfers


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(folder, name):
    with gzip.open(folder / (name + ".json.gz"), "rt") as f:
        return json.load(f)


def checks(report):
    require(report["checks"] and all(value is True for value in report["checks"].values()),
            "reported failure")


def verify(row, case, total):
    target = case.removesuffix("-big")
    events = row["kills"]
    require(len(events) == total and row["target"] == target, case)
    require(row["phase"] == "running" and row["broken"] is None and row["asked"] > 0, "guest")
    checks(row)
    if case.endswith("-big"):
        require(row["cpus"] == 4 and row["filled_mib"] == 1536
                and row["checks"]["the memory that was filled reads back as written"], "fill")
    disk = row["disk"]
    require(disk["wrong"] == 0 and disk["errors"] == [] and disk["reads"] > 0
            and disk["writes"] - disk["reads"] in (0, 1), "disk")
    expected = {"monitor", "keeper", "young", "heir"} if case == "mixed" else {target}
    require({e["target"] for e in events} == expected, "unexpected target")
    life, at = 1, -1
    for event in events:
        require(event["survived"] is True and event["t_ms"] > at, "event order")
        at = event["t_ms"]
        if target == "storage":
            require(event["replacement_pid"] != event["storage_pid"], "storage did not change")
        if event["target"] != "keeper":
            require(event["life"] > life and event["standstill_ms"] > 0
                    and event["waited_ms"] > 0, "handoff")
            life = event["life"]
    return max(e.get("standstill_ms", 0) for e in events), max(e.get("waited_ms", 0) for e in events)


def matrix(folder):
    for case in ("monitor", "monitor-big", "mixed", "young", "crash", "storage"):
        n = 60 if case == "storage" else 100
        print(folder.name, case, n, *verify(read(folder, "kills-nine-" + case), case, n))
    for name, target in [("stock-monitor", "monitor"), ("nine-both", "both")]:
        row = read(folder, "kills-" + name)
        require(row["phase"] == "stopped" and row["broken"] and len(row["kills"]) == 1
                and row["kills"][0]["survived"] is False and row["target"] == target, name)
    points = read(folder, "points")
    checks(points)
    counts = Counter(e["point"] for e in points["deaths"] if e["survived"] is True and e["reached"])
    print(folder.name, "reached", sum(counts.values()), "attempts", len(points["deaths"]))
    require(len(counts) == 26 and all(e["survived"] is True for e in points["deaths"])
            and counts == {k: v["deaths"] for k, v in points["points"].items()}, "injection sites")
    require(all(cpu["did"] > 0 and not cpu["wrong"] for cpu in points["counts"]), "device counts")
    for name in ("renewal", "upgrade", "stream"):
        record = read(folder, name)
        checks(record)
        if name != "stream":
            require(record["machines"] == record["canary_checks"] == len(record["ready_ns"]) == 6
                    and len(record["standstill_ms"]) == 6
                    and all(0 < t <= 10000000000 for t in record["ready_ns"].values()),
                    "incomplete rollout or readiness deadline exceeded")
            print(folder.name, name, max(record["standstill_ms"]), max(record["ready_ns"].values()) / 1e6)
    require(transfers(read(folder, "transactions")) == 901, "payments")



def combined(folder):
    for target in ("drop-keeper", "drop-spare", "monitor", "all-three"):
        row = read(folder, "loaded-" + target)
        require(row["target"] == target and row["filled_mib"] == 1536 and row["cpus"] == 4,
                "wrong large-guest trial")
        if target == "all-three":
            require(row["phase"] == "stopped" and row["broken"] and len(row["kills"]) == 1
                    and row["kills"][0]["survived"] is False, "triple control")
            continue
        require(row["checks"]["the memory that was filled reads back as written"]
                and [e["life"] for e in row["kills"]] == list(range(2, 52)), "single takeover")
        print(folder.name, target, row["asked"], row["disk"]["writes"], *verify(row, target, 50))


def transport(folder):
    from benchmarks.service_delay import analyze

    totals = {}
    for index in (1, 2):
        data = read(folder, "transport-" + str(index))
        require(data["hints"] == "transport", "missing socket policy trial")
        for label, result in sorted(analyze(data).items()):
            mode = label.split("/")[1]
            late, requests, worst, retrans = totals.get(mode, (0, 0, 0, 0))
            totals[mode] = (late + result["late"], requests + result["requests"],
                            max(worst, result["worst_ms"]), retrans + result["client_retrans"])
            print(index, label, result["late"], result["requests"], round(result["worst_ms"], 2))
    print(totals)


if __name__ == "__main__":
    matrix(here / "old30")
    matrix(here / "repeat30")
    combined(here / "large")
    transport(here / "timer")
