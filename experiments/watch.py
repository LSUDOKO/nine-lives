"""One-shot Virtax recovery. Distribute one manifest to independent watchers."""

import argparse
import hashlib
import json
import secrets
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiments.fenced_point import info, require
from experiments.power import Power
from experiments.rescue import boot_disk, capture, recover, save, stopped
from prove.lab import made, vx


def elect(db, source, plan, candidate):
    db.execute("PRAGMA synchronous=FULL")
    with db:
        db.execute("BEGIN IMMEDIATE")
        if candidate is None:
            db.execute(
                "CREATE TABLE IF NOT EXISTS grants(vm TEXT PRIMARY KEY,plan TEXT,owner TEXT)"
            )
            db.execute("INSERT OR IGNORE INTO grants VALUES(?,?,NULL)", (source, plan))
        row = db.execute(
            "SELECT plan,owner FROM grants WHERE vm=?", (source,)
        ).fetchone()
        if not row or row[0] != plan:
            return False
        if candidate is None:
            return row[1] is None
        db.execute(
            "UPDATE grants SET owner=? WHERE vm=? AND owner IS NULL",
            (candidate, source),
        )
        return (
            db.execute("SELECT owner FROM grants WHERE vm=?", (source,)).fetchone()[0]
            == candidate
        )


def key(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()


def poll(plan, candidate):
    import inspect

    members = plan["members"]
    require(
        len(members) == len(set(members)) == 3 and plan["source"] not in members,
        "invalid voter set",
    )
    program = (
        "import json,sqlite3,sys\n"
        + inspect.getsource(elect)
        + """
import os
if not os.path.ismount('/votes'): raise RuntimeError('missing voter volume')
request=json.loads(sys.argv[1])
mode='rwc' if request[-1] is None else 'rw'
db=sqlite3.connect('file:/votes/nine-votes.sqlite?mode='+mode, uri=True)
db.execute('PRAGMA synchronous=EXTRA')
result=elect(db,*request)
db.close()
if result: os.sync()
print(json.dumps(result))
"""
    )
    payload = json.dumps([plan["source"], key(plan), candidate])

    def ask(member):
        try:
            vm = info(member)
            if vm["id"] != member or vm["phase"] != "running":
                return None
            result = vx(
                "machine", "exec", member, "--", "python3", "-c", program, payload
            )
            return json.loads(result) is True
        except (subprocess.SubprocessError, ValueError, KeyError):
            return None

    with ThreadPoolExecutor(3) as pool:
        replies = dict(zip(members, pool.map(ask, members)))
        return [node for node, ok in replies.items() if ok], sum(
            x is False for x in replies.values()
        )


def votes(plan, candidate):
    return poll(plan, candidate)[0]


def arm(directory, source, members, network, target, power=None):
    require(
        len(set(members)) == len(members) == 3 and source not in members,
        "need three different voters",
    )
    state = capture(directory, source)
    disk = made("disk", "copy", state["disk"])
    vx("disk", "wait", disk)
    state.update(
        copy=disk, phase="copied", members=members, network=network, target=target
    )
    if power is not None:
        state["power"] = power.binding
        power.check(state, "On")
        for member in members:
            voter = info(member)
            require(
                voter["on"] and voter["on"] != state["origin"], "voter on failed worker"
            )
    require(len(votes(state, None)) == 3, "incomplete or conflicting enrollment")
    save(directory, state)
    return state


def watch(plan, directory, limit, power=None):
    require(("power" in plan) == (power is not None), "power configuration mismatch")
    require(
        plan["phase"] == "copied" and boot_disk(plan) == plan["disk"], "wrong point"
    )
    directory.mkdir(mode=0o700)
    candidate = secrets.token_hex(16)
    end = time.monotonic() + limit
    (directory / "watching").touch()
    while True:
        vm = info(plan["source"])
        require(vm["id"] == plan["source"], "wrong source")
        if vm["phase"] == "stopped":
            break
        require(time.monotonic() < end, "source still active")
        time.sleep(0.25)
    stopped(plan, power)
    while True:
        granted, refusals = poll(plan, candidate)
        if len(granted) >= 2 or refusals >= 2 or time.monotonic() >= end:
            break
        if len(granted) == 1:
            (directory / "minority").touch()
        time.sleep(0.3)
        stopped(plan, power)
    result = {"candidate": candidate, "votes": granted, "won": len(granted) >= 2}
    if result["won"]:
        stopped(plan, power)
        require(boot_disk(plan) == plan["disk"], "point unavailable")
        save(directory, plan)
        result["replacement"] = recover(
            directory, plan["network"], plan["target"], power
        )["replacement"]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    ops = parser.add_subparsers(dest="action", required=True)
    setup = ops.add_parser("arm")
    setup.add_argument("directory", type=Path)
    setup.add_argument("source")
    setup.add_argument("--members", nargs=3, required=True)
    setup.add_argument("--network", required=True)
    setup.add_argument("--target")
    start = ops.add_parser("watch")
    start.add_argument("manifest", type=Path)
    start.add_argument("directory", type=Path)
    start.add_argument("--seconds", type=int, default=3600)
    for cmd in (setup, start):
        cmd.add_argument(
            "--power-config", type=Path, help="private read-only Redfish configuration"
        )
    args = parser.parse_args()
    power = Power(args.power_config) if args.power_config else None
    if args.action == "arm":
        answer = arm(
            args.directory, args.source, args.members, args.network, args.target, power
        )
    else:
        answer = watch(
            json.loads(args.manifest.read_text()), args.directory, args.seconds, power
        )
    print(json.dumps(answer))
