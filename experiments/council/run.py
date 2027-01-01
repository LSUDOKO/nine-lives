"""Run the six-slot recovery schedule on separate disposable runners."""

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from experiments.council.protocol import (
    check,
    device,
    digest,
    execute,
    initial,
    select,
    validate,
)
from experiments.duplex import transport
from experiments.offsite import start
from prove.lab import vx

VOTER = Path(__file__).with_name("voter.py").read_text()
# slot, ballot, proposer, voters. C misses the last accept before A dies.
ROUNDS = [
    (1, 1, 0, [0, 1, 2]),
    (2, 2, 1, [0, 1, 2]),
    (3, 1, 0, [0, 1, 2]),
    (3, 5, 1, [1, 2]),
    (4, 3, 2, [1, 2]),
    (5, 2, 1, [1, 2]),
    (6, 3, 2, [1, 2]),
]


def local(vm, *args):
    return json.loads(
        vx("machine", "exec", vm, "--", "python3", "-c", VOTER, json.dumps(args))
    )


def exchange(report, slot, ballot, owner, members, phase, proposal, prev):
    me = report["id"]
    key = 100 * slot + 10 * ballot + int(phase == "accept")
    ask = f"ask-{key}"
    if me == owner:
        transport("send", ask, [slot, ballot, phase, proposal])
    else:
        s, b, p, proposal = transport("receive", ask, seconds=420)
        check([s, b, p] == [slot, ballot, phase], "wrong message")
    if phase == "accept":
        validate(prev, proposal)
    receipt = local(report["vm"], phase, slot, ballot, proposal)
    check(receipt[0] is True, "rejected proposal")
    report["votes"].append([slot, ballot, phase, receipt[3], digest(receipt[4])])
    if me != owner:
        transport("send", f"reply-{key * 10 + me}", receipt)
        return None
    receipts = {me: receipt}
    for peer in members:
        if peer != me:
            receipts[peer] = transport(
                "receive", f"reply-{key * 10 + peer}", seconds=420
            )
    return select(receipts, slot, ballot, proposal)


def run(r):
    device()  # Pin before creating a voter VM triggers device events.
    me = r["id"]
    r["vm"] = start()
    prev = initial()
    for slot, ballot, owner, members in ROUNDS:
        failed = (slot, ballot) == (3, 1)
        leader = me == owner
        args = r, slot, ballot, owner
        chosen = exchange(*args, members, "prepare", None, prev)
        process = None
        if leader:
            if chosen is None:
                chosen, process = execute(prev, me)
                r["ran"].append(slot)
            else:
                validate(prev, chosen)
                r["adopted"] = digest(chosen)
        voters = members[:2] if failed else members
        if me in voters:
            accepted = exchange(*args, voters, "accept", chosen, prev)
        key = f"ready-{10 * slot + ballot}"
        if leader:
            check(accepted == chosen, "wrong decision")
            if failed:
                r["withheld"] = digest(chosen)
                process.kill()
                check(process.wait() == -signal.SIGKILL, "monitor survived")
                subprocess.run(
                    [
                        "sudo",
                        "--preserve-env=GITHUB_ACTIONS,ROLE",
                        "python3",
                        "-m",
                        "experiments.duplex",
                        "cut",
                    ],
                    check=True,
                )
                r["loss"] = json.loads(Path("loss.json").read_text())
                return
            if process:
                process.communicate(timeout=5)
                check(process.returncode == 0, "unexpected monitor exit")
            transport("send", key, chosen)
        else:
            try:
                chosen = transport("receive", key, seconds=30 if failed else 420)
            except TimeoutError:
                if not failed:
                    raise
                r["timeout"] = slot
                continue
        check(not failed, "old owner announced a decision")
        validate(prev, chosen)
        if ballot == 5:
            stale = local(r["vm"], "accept", 3, 1, chosen)
            check(stale[:4] == [False, 3, 5, 5], "stale writer not fenced")
            r["stale"] = stale[:4]
        r["learned"].append(chosen)
        prev = chosen


def audit(records):
    check(
        len(records) == 3
        and len({r["boot"] for r in records}) == len({r["vm"] for r in records}) == 3,
        "need three runners",
    )
    a, b, c = sorted(records, key=lambda r: r["id"])
    check(
        [r["id"] for r in (a, b, c)] == [0, 1, 2]
        and all(r["passed"] is True for r in records),
        "failed runner",
    )
    check(
        a["loss"]["monitors"] and "virtax-vmm" in a["loss"]["processes"],
        "missing stack failure",
    )
    history = b["learned"]
    check(
        len(history) == 6 and history == c["learned"] and a["learned"] == history[:2],
        "different histories",
    )
    check(a["withheld"] == b["adopted"] == digest(history[2]), "lost hidden decision")
    check([v["executor"] for v in history] == [0, 1, 0, 2, 1, 2], "wrong placement")
    for r in (b, c):
        check(
            r["timeout"] == 3 and r["stale"] == [False, 3, 5, 5], "no stale rejection"
        )
    prev = initial()
    for item in history:
        validate(prev, item)
        prev = item
    for r in records:
        check(
            r["ran"] == [v["slot"] for v in history if v["executor"] == r["id"]],
            "unexpected re-execution",
        )
        expected = []
        for slot, ballot, _, members in ROUNDS:
            if r["id"] not in members:
                continue
            value = history[slot - 1]
            prior = ballot == 5 and r["id"] == 1
            expected.append(
                [slot, ballot, "prepare", int(prior), digest(value if prior else None)]
            )
            if (slot, ballot, r["id"]) != (3, 1, 2):
                expected.append([slot, ballot, "accept", ballot, digest(value)])
        check(r["votes"] == expected, "missing or inconsistent vote")
    return int.from_bytes(bytes.fromhex(prev["ram"])[:2], "little")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(
            "Final shared word",
            audit([json.loads(Path(p).read_text()) for p in sys.argv[1:]]),
        )
    else:
        node = int(os.environ["NODE_ID"])
        record = {
            "id": node,
            "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "votes": [],
            "ran": [],
            "learned": [],
            "passed": False,
        }
        try:
            run(record)
            record["passed"] = True
        finally:
            Path(f"node-{node}.json").write_text(json.dumps(record))
