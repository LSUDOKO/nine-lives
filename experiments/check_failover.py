"""Replay independent KVM observations, including the failed shutdown."""

import gzip
import json
from pathlib import Path

from benchmarks import mirror
from experiments import duplex, tcp_trial
from experiments.fenced_point import require

DIR = Path(__file__).resolve().parents[1] / "evidence" / "2027-01-01-failover"
LIVE = (53183794436, 53184552436)
READS = (53184005374, 53184555620)
BINARY = 53184674855


def read(run, kind):
    return json.loads(gzip.decompress((DIR / f"{run}-{kind}.json.gz").read_bytes()))


def witnessed(a, b):
    k = duplex.audit(a, b)
    require(
        a["passed"] is True
        and b["passed"] is True
        and b["upstream"]["passed"] is False,
        "invalid witness",
    )
    require(
        {"virtax-worker", "virtax-control", "virtax-vmm"}
        <= set(a["loss"]["processes"]),
        "incomplete stack loss",
    )
    require(
        len(b["elapsed_ms"]) == 9
        and all(x > 0 for x in b["elapsed_ms"])
        and b["elapsed_ms"][k - 1] >= 25000,
        "missing timeout",
    )
    require(b["client"][0] == "127.0.0.1" and b["client"][1] > 0, "missing client")
    return k, b["elapsed_ms"][k - 1]


def audit():
    boots = set()
    results = []
    for run in LIVE:
        a, b = read(run, "source"), read(run, "destination")
        k, ms = witnessed(a, b)
        boots.update([a["boot"], b["boot"]])
        results.append(f"{run} lost reply {k}, takeover request {ms:.3f} ms")
    require(len(boots) == 2 * len(LIVE), "reused runner boot")
    failure = read(53184325860, "binary")
    require(
        failure["passed"] is False
        and len(failure["answers"]) == 300
        and "bridge" not in failure,
        "lost negative record",
    )
    binary = read(BINARY, "binary")
    require(binary["passed"] is True, "incomplete session")
    tcp_trial.audit(binary)
    peak = max(row[2] for row in binary["answers"]) / 1e6
    results.append(
        f"{BINARY} {binary['bridge']['fence']} bytes before fence, worst {peak:.3f} ms"
    )
    machines = set()
    for run in READS:
        for trial in (1, 2):
            r = read(run, f"mirror-{trial}")
            require(not machines.intersection(r["machines"]), "duplicate trial")
            machines.update(r["machines"])
            stats = mirror.audit(r)
            results.append(f"{run}/{trial} {stats}")
    return results


if __name__ == "__main__":
    print(*audit(), sep="\n")
