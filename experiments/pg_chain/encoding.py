"""Within-runner crossover comparison. No pooling receipts between trials."""

import json
import math
import subprocess
import sys
from pathlib import Path
from statistics import median

from experiments.continuity import require


def counters(nodes):
    # Count each node's *outgoing* bytes once, on the bridge side of its
    # veth. These include guest and cluster traffic, not just VM state.
    cpu = sent = 0
    for node in nodes:
        require(node in {"pg1", "pg2", "pg3", "pg4"}, "unexpected worker")
        unit = Path("/sys/fs/cgroup/system.slice") / f"pg-lab-{node}.service"
        stats = dict(
            line.split() for line in (unit / "cpu.stat").read_text().splitlines()
        )
        cpu += int(stats["usage_usec"])
        sent += int(
            Path(f"/sys/class/net/peer{node[2:]}/statistics/rx_bytes").read_text()
        )
    return {"cpu_us": cpu, "bytes": sent}


def shaper(node):
    result = subprocess.check_output(
        ["tc", "-s", "qdisc", "show", "dev", "peer" + node[2:]], text=True
    )
    require("qdisc tbf" in result and "rate 1Gbit" in result, "missing ingress limit")
    return result


def measure(event):
    writes = sum(event["armed"]) - sum(event["before"])
    seconds = event["sample_s"]
    require(writes > 0 and math.isfinite(seconds) and seconds >= 5, "invalid sample")
    start, end = event["resources"]
    values = {k: end[k] - start[k] for k in ("cpu_us", "bytes")}
    require(all(v > 0 for v in values.values()), "missing resource delta")
    return {
        "writes_s": writes / seconds,
        "cpu_us_per_write": values["cpu_us"] / writes,
        "bytes_per_write": values["bytes"] / writes,
        "cpu_cores": values["cpu_us"] / seconds / 1e6,
        "MB_s": values["bytes"] / seconds / 1e6,
    }


def summarize(records):
    require(
        len(records) == 5 and {r["trial"] for r in records} == set(range(1, 6)),
        "missing trial",
    )
    for key in ("host_boot", "boot"):
        require(len({r[key] for r in records if r[key]}) == 5, "reused kernel")
    profiles = {r.get("profile", "unlimited") for r in records}
    require(profiles in ({"unlimited"}, {"gigabit"}), "mixed link profiles")
    pairs = []
    for r in records:
        require(len(r["turns"]) == 3, "incomplete sequence")
        modes = {False: [], True: []}
        for n, t in enumerate(r["turns"], 1):
            require(t["compressed"] is ((r["trial"] + n) % 2 == 0), "unexpected order")
            if "gigabit" in profiles:
                require(
                    "qdisc tbf" in t["shaper"] and "rate 1Gbit" in t["shaper"],
                    "missing limit",
                )
            modes[t["compressed"]].append(measure(t))
        pair = {}
        for key in modes[True][0]:
            raw, compressed = [
                median(row[key] for row in modes[m]) for m in (False, True)
            ]
            pair[key] = [raw, compressed, compressed / raw]
        pairs.append(pair)
    return {
        "pairs": pairs,
        "median_ratio": {k: median(p[k][2] for p in pairs) for k in pairs[0]},
    }


def replay(root):
    from experiments.pg_chain.verify import verify_loaded

    records = []
    for trial in range(1, 6):
        folder = root / f"chain-{trial}"
        r = json.loads((folder / "chain.json").read_text())
        require(r["trial"] == trial, "mislabeled artifact")
        require(
            r["data_disk"]
            and r["mount"] == r["mount_after"]
            and r["mount"].split()[1:3]
            in (["/data", "ext4"], ["/data", "xfs"], ["/data", "btrfs"]),
            "missing database volume",
        )
        verify_loaded(r, folder / "receipts.tsv.gz", "namespaces")
        records.append(r)
    return summarize(records)


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1])), indent=2))
