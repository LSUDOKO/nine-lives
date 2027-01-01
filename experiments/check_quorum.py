"""Replay recorded checks without a GitHub token, KVM or the original runners."""

import gzip
import json
from pathlib import Path

from experiments.council.run import audit as council
from experiments.fenced_point import require
from experiments.race.pages import audit as race
from experiments.watch_trial import audit as watch

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-01-quorum"


def read(name):
    with gzip.open(ROOT / (name + ".json.gz")) as disk:
        return json.load(disk)


def main():
    require(
        council([read(f"53187934872-node-{i}") for i in range(3)]) == 312, "lost update"
    )
    print("Hidden decision recovered, six slots, shared word 312")
    require(
        race(*(read(f"53188059615-cpu-{i}") for i in range(2))) == 642, "lost write"
    )
    print("Six stale attempts retried, twelve commits, shared word 642")
    expected = {"53187146137-watch"} | {
        f"{run}-watch-{scenario}"
        for run in (53187716229, 53188204513, 53188715188)
        for scenario in ("yes", "no")
    }
    for path in sorted(ROOT.glob("*-watch*.json.gz")):
        name = path.name.removesuffix(".json.gz")
        expected.remove(name)
        r = read(name)
        if name in FAILED:
            require(
                r["passed"] is False
                and r["minority"]
                and not any(w["won"] for w in r["watchers"]),
                "missing negative record",
            )
            print(name, "failed as recorded")
            continue
        require(
            r["passed"] is True and bool(r.get("minority")) == name.endswith("-yes"),
            "bad scenario",
        )
        if "volumes" in r:
            require(len(set(r["volumes"])) == 3, "shared voter disk")
        watch(r)
        print(name, "verified in", round(r["verified_ms"], 3), "ms")

    require(not expected, "missing watcher report")


FAILED = {"53187716229-watch-yes", "53188204513-watch-yes"}
if __name__ == "__main__":
    main()
