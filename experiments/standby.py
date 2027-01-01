"""Prepare an isolated, deterministic single-disk service before its first input.

Both guests will run. Restrict all external I/O to the single TCP gateway.
Never clone a production guest with independent writers or external effects.
"""

import argparse
import json
from pathlib import Path

from experiments.fenced_point import info, require
from experiments.rescue import boot_disk, capture, save
from prove.lab import address, made, vx


def prepare(directory, source, network, target=None):
    # capture creates a new private directory. An interrupted create may already
    # have succeeded, so never issue a second create from the same manifest.
    state = capture(directory, source)
    require(not target or target != state["origin"], "target is the source worker")
    require(boot_disk(state) == state["disk"], "wrong point")
    state.update(phase="copying", network=network, target=target)
    save(directory, state)
    copy = made("disk", "copy", state["disk"])
    require(copy != state["disk"], "shared disk")
    vx("disk", "wait", copy)
    state.update(phase="forking", copy=copy)
    save(directory, state)
    clone = made(
        "machine",
        "create",
        copy,
        "--point",
        state["point"],
        "--net",
        f"eth0={network}",
        "--wait",
        *(["--on", target] if target else []),
    )
    require(clone != state["source"], "same machine")
    state.update(phase="checking", standby=clone)
    save(directory, state)
    a, b = info(state["source"]), info(clone)
    require(
        a["phase"] == b["phase"] == "running" and a["on"] == state["origin"],
        "pair not running",
    )
    require(not target or b["on"] == target, "wrong placement")
    primary, replica = address(a["id"]), address(b["id"])
    require(primary != replica, "duplicate service address")
    state.update(phase="paired", primary=primary, replica=replica, destination=b["on"])
    save(directory, state)
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("source")
    parser.add_argument("--network", required=True)
    parser.add_argument("--target")
    parser.add_argument(
        "--isolated",
        action="store_true",
        required=True,
        help="Both copies can safely run with no outside effects",
    )
    args = parser.parse_args()
    print(
        json.dumps(
            prepare(args.directory, args.source, args.network, args.target), indent=2
        )
    )
