"""Single-controller capture and restore for a single-disk Virtax guest."""

import argparse
import fcntl
import json
import os
from pathlib import Path

from experiments.fenced_point import info, require
from prove.lab import made, vx


def save(directory, state):
    tmp = directory / "pending"
    with tmp.open("w") as f:
        json.dump(state, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(directory / "state.json")
    fd = os.open(directory, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def boot_disk(state):
    p = json.loads(vx("point", "get", state["point"], "--json"))
    require(
        p["id"] == state["point"]
        and p["of"] == state["source"]
        and p["ready"] is True
        and not p.get("doubtful"),
        "untrusted point",
    )
    require(len(p["disks"]) == 1, "expected exactly one disk")
    return p["disks"][0]["disk"]


def capture(directory, source):
    directory.mkdir(mode=0o700)
    vm = info(source)
    require(vm["phase"] == "running", "source must be running")
    point = made("machine", "capture", vm["id"])
    state = {
        "source": vm["id"],
        "origin": vm["on"],
        "point": point,
        "phase": "capturing",
    }
    save(directory, state)
    vx("point", "wait", point)
    state.update(phase="ready", disk=boot_disk(state))
    save(directory, state)
    return state


def stopped(state, power=None):
    vm = info(state["source"])
    require(
        vm["id"] == state["source"] and vm["phase"] == "stopped", "source not stopped"
    )

    if "power" in state:
        require(
            power is not None and vm.get("on") in (None, "", state["origin"]),
            "missing power check or relocated VM",
        )
        power.check(state, "Off")


def recover(directory, network, target, power=None):
    with (directory / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = json.loads((directory / "state.json").read_text())
        stopped(state, power)
        if state["phase"] == "ready":
            require(boot_disk(state) == state["disk"], "point changed")
            state.update(phase="copying", network=network, target=target)
            save(directory, state)
            disk = made("disk", "copy", state["disk"])
            state.update(phase="copied", copy=disk)
            save(directory, state)
        require(
            (network, target) == (state["network"], state["target"]),
            "placement changed",
        )
        if state["phase"] == "copied":
            vx("disk", "wait", state["copy"])
            stopped(state, power)
            state.update(phase="creating")
            save(directory, state)
            vm = made(
                "machine",
                "create",
                state["copy"],
                "--point",
                state["point"],
                "--net",
                f"eth0={network}",
                "--wait",
                *(["--on", target] if target else []),
            )
            state.update(phase="created", replacement=vm)
            save(directory, state)
        require(
            state["phase"] in ("created", "restored"),
            "uncertain operation, reconcile in Virtax",
        )
        current = info(state["replacement"])
        require(
            current["id"] == state["replacement"] != state["source"]
            and current["phase"] == "running"
            and (not target or current["on"] == target),
            "unverified replacement",
        )
        stopped(state, power)
        state.update(phase="restored", destination=current["on"])
        save(directory, state)
        return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for name in ["capture", "restore"]:
        command = sub.add_parser(name)
        command.add_argument("directory", type=Path)
        if name == "capture":
            command.add_argument("source")
        else:
            command.add_argument("--network", required=True)
            command.add_argument("--target")
    args = parser.parse_args()
    result = (
        capture(args.directory, args.source)
        if args.operation == "capture"
        else recover(args.directory, args.network, args.target)
    )
    print(json.dumps(result, indent=2))
