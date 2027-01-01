"""Three fixed, trusted voters. A unique proposer owns each ballot within a slot."""

import hashlib
import json
import os
import subprocess
from functools import cache
from pathlib import Path

VOTERS = {0, 1, 2}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def select(receipts, slot, ballot, proposal=None):
    check(set(receipts) <= VOTERS and len(receipts) >= 2, "no quorum")
    highest = 0
    choice = None
    for ok, s, b, accepted, value in receipts.values():
        check(
            ok is True
            and (s, b) == (slot, ballot)
            and 0 <= accepted <= b
            and (value is None) == (accepted == 0),
            "wrong ballot",
        )
        if proposal is not None:
            check(accepted == ballot and value == proposal, "unmatched acceptance")
        if accepted > highest:
            highest, choice = accepted, value
        elif accepted == highest:
            check(choice == value, "equivocation")
    return choice


def initial():
    return {"slot": 0, "cpu": [[0, 0, 2], [100, 0, 2]], "ram": bytes(4096).hex()}


def validate(prev, new):
    slot = prev["slot"] + 1
    i = (slot - 1) % 2
    check(
        new["slot"] == slot
        and new["parent"] == digest(prev)
        and new["dirty"] in (2, 3)
        and new["executor"] in VOTERS,
        "wrong generation",
    )
    check(
        len(new["cpu"]) == 2 and new["cpu"][1 - i] == prev["cpu"][1 - i],
        "inactive CPU changed",
    )
    ax, ip, flags = new["cpu"][i]
    check(
        ax == prev["cpu"][i][0] + 1 and ip == 6 and flags & 2 and flags < 4096,
        "register mismatch",
    )
    page = bytearray.fromhex(prev["ram"])
    page[:2] = ((int.from_bytes(page[:2], "little") + ax) % 65536).to_bytes(2, "little")
    check(new["ram"] == page.hex(), "incoherent page")


@cache
def device():
    """Share one KVM system descriptor across steps. VM descriptors stay private."""
    return os.open("/dev/kvm", os.O_RDWR)


def execute(prev, owner):
    slot = prev["slot"] + 1
    i = (slot - 1) % 2
    cpu = [*prev["cpu"]]
    child = subprocess.Popen(
        [str(Path("out/step").resolve()), str(device())],
        pass_fds=(device(),),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        print(i, *cpu[i], file=child.stdin)
        print(prev["ram"], file=child.stdin, flush=True)
        ax, ip, flags, dirty = map(int, child.stdout.readline().split())
        cpu[i] = [ax, ip, flags]
        value = {
            "slot": slot,
            "cpu": cpu,
            "ram": child.stdout.readline().strip(),
            "executor": owner,
            "dirty": dirty,
            "parent": digest(prev),
        }
        validate(prev, value)
        return value, child
    except BaseException:
        child.kill()
        child.wait()
        raise
