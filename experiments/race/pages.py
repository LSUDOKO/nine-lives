"""A bounded optimistic scheduler. One writable page, two speculative CPUs."""

import json
import os
import subprocess
import sys
from pathlib import Path

from experiments.council.protocol import check, device, digest, initial
from experiments.duplex import transport

ROUNDS = 6


def proposal(base, cpu):
    arg = " ".join(map(str, [cpu, *base["cpu"][cpu]])) + "\n" + base["ram"] + "\n"
    raw = subprocess.run(
        ["out/step", str(device())],
        pass_fds=(device(),),
        input=arg,
        timeout=10,
        capture_output=True,
        text=True,
        check=True,
    )
    regs, page = raw.stdout.splitlines()
    ax, ip, flags, dirty = map(int, regs.split())
    return {
        "cpu": cpu,
        "regs": [ax, ip, flags],
        "dirty": dirty,
        "page": page,
        "read": digest(base),
    }


class Conflict(ValueError):
    pass


def commit(base, attempt):
    if attempt["read"] != digest(base):
        raise Conflict("obsolete version")
    i = attempt["cpu"]
    check(i in (0, 1) and attempt["dirty"] in (2, 3), "invalid write")
    ax, ip, flags = attempt["regs"]
    check(
        ax == base["cpu"][i][0] + 1 and ip == 6 and flags & 2 and flags < 4096,
        "wrong CPU",
    )
    page = bytearray.fromhex(base["ram"])
    page[:2] = ((int.from_bytes(page[:2], "little") + ax) % 65536).to_bytes(2, "little")
    check(attempt["page"] == page.hex(), "incoherent memory")
    regs = list(base["cpu"])
    regs[i] = attempt["regs"]
    return {"slot": base["slot"] + 1, "cpu": regs, "ram": page.hex()}


def merge(base, pair, first):
    check([p["cpu"] for p in pair] == [0, 1], "wrong membership")
    commit(base, pair[1 - first])
    updated = commit(base, pair[first])
    try:
        commit(updated, pair[1 - first])
    except Conflict:
        return updated
    raise ValueError("stale writer accepted")


def run(report):
    device()
    me = report["id"]
    transport("send", f"ready-{me}", report["boot"])
    other = transport("receive", f"ready-{1 - me}", seconds=240)
    check(other != report["boot"], "same runner")
    current = initial()
    for turn in range(ROUNDS):
        pair = [None, None]
        pair[me] = proposal(current, me)
        # Both sides execute from the same version before learning the peer's update.
        transport("send", f"ask-{2 * turn + me}", pair[me])
        pair[1 - me] = transport("receive", f"ask-{2 * turn + 1 - me}")
        first = turn % 2
        base = merge(current, pair, first)
        if first != me:
            retry = proposal(base, me)
            transport("send", f"reply-{turn}", retry)
        else:
            retry = transport("receive", f"reply-{turn}")
        check(retry["cpu"] != first, "wrong retry")
        current = commit(base, retry)
        report["log"].append([pair, retry, digest(current)])
    report["passed"] = True


def audit(a, b):
    check(
        a["passed"]
        and b["passed"]
        and {a["id"], b["id"]} == {0, 1}
        and a["boot"] != b["boot"],
        "missing execution",
    )
    check(a["log"] == b["log"] and len(a["log"]) == ROUNDS, "divergence")
    current = initial()
    for i, (pair, retry, h) in enumerate(a["log"]):
        base = merge(current, pair, i % 2)
        check(retry["cpu"] == 1 - i % 2, "wrong replay")
        current = commit(base, retry)
        check(digest(current) == h, "wrong state")
    return int.from_bytes(bytes.fromhex(current["ram"])[:2], "little")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        print(
            "Shared word",
            audit(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])),
        )
    else:
        cpu = int(os.environ["CPU"])
        record = {
            "id": cpu,
            "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "log": [],
            "passed": False,
        }
        try:
            run(record)
        finally:
            Path(f"cpu-{cpu}.json").write_text(json.dumps(record))
