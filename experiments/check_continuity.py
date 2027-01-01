"""Audit recorded observations without a cluster. Run as python3 -m experiments.check_continuity."""

import gzip
import json
from pathlib import Path

from benchmarks.roundtrip import scheduled, verify
from experiments import continuity, streams
from experiments.fenced_point import require

BASE = Path(__file__).resolve().parents[1] / "evidence" / "2027-01-01-continuity"
EXPECTED = [[i, i * 17] for i in range(1, 8)]


def read(name):
    return json.loads((BASE / name).read_text())


def point(r):
    require(
        r["passed"] is True
        and r["refused_live"] is True
        and len({r["observer"], r["source"], r["restored"]}) == 3,
        "missing VM",
    )
    require(
        r["point"]
        and len(bytes.fromhex(r["identity_sha256"])) == 32
        and r["entries"] == EXPECTED,
        "wrong restored queue",
    )
    require(
        r["prefixes"] == [3, 4, 5, 6, 6, 6, 7]
        and r["interruptions"] == ["4", "5", "6", "publish", "append", "7"],
        "missing interruption",
    )


def offsite(r):
    require(
        r["passed"] is True
        and r["source"] != r["destination"]
        and r["boot"]
        and r["target_boot"]
        and r["boot"] != r["target_boot"],
        "missing second runner",
    )
    require(r["acked"] == EXPECTED[:6] and r["ledger"] == EXPECTED, "incorrect queue")


def rescue(r):
    require(
        r["before"]
        and r["after"] == r["before"]
        and r["repeated"] is True
        and r["refused_live"] is True,
        "missing guest or refusal",
    )
    require(
        r["source"] != r["replacement"]
        and r["destination"] == r["target"]
        and r["disk"] != r["copy"]
        and r["phase"] == "restored",
        "wrong replacement",
    )


def metrics(profile, trial):
    path = BASE / f"{profile}-{trial}.json.gz"
    r = json.loads(gzip.decompress(path.read_bytes()))
    require(r["hints"] == profile and r["heavy"] is True, "profile mismatch")
    verify(r)
    for mode in sorted({row["mode"] for row in r["rows"]}):
        rows = [row for row in r["rows"] if row["mode"] == mode]
        delays = [ns for row in rows for ns in scheduled(row)[0]]
        yield (
            profile,
            trial,
            mode,
            len(delays),
            sum(d >= 100000000 for d in delays),
            round(max(delays) / 1e6, 3),
            max(row["pause_us"] for row in rows) / 1000,
        )


def audit():
    continuity.audit(read("../2027-01-01-bank/concurrent.json"))
    stream = read("streams.json")
    require(
        stream["passed"] is True and len(set(stream["machines"])) == 3,
        "incomplete stream",
    )
    streams.audit(stream)
    point(read("replay.json"))
    offsite(read("offsite.json"))
    rescue(read("rescue.json"))
    return [
        row
        for profile in ("feedback", "lanes")
        for trial in (1, 2)
        for row in metrics(profile, trial)
    ]


if __name__ == "__main__":
    rows = audit()
    print("Verified bank, stream, replay, offsite and rescue records")
    print("profile trial mode requests late max_delay_ms max_pause_ms")
    for row in rows:
        print(*row)
