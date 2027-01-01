"""Two watchers race after the loss of a stock VMM. Only the new lab VM is killed."""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from experiments.fenced_point import info, require
from experiments.watch import arm, votes
from prove.lab import address, holders, made, vx

SERVER = """
import secrets,socket,os
identity=secrets.token_hex(24)
with socket.create_server(('0.0.0.0',8838)) as server:
    while True:
        conn,_=server.accept()
        with conn:
            conn.sendall(identity.encode())
"""


def audit(r):
    owners = r["watchers"]
    require(
        len(owners) == 2 and sum(w["won"] for w in owners) == 1, "wrong winner count"
    )
    require(len({w["candidate"] for w in owners}) == 2, "duplicate candidate")
    members = r["plan"]["members"]
    require(
        len(set(members)) == 3
        and all(
            set(w["votes"]) <= set(members) and w["won"] == (len(set(w["votes"])) >= 2)
            for w in owners
        ),
        "invalid voter set",
    )
    if "minority" in r:
        require(
            r["minority"] is True
            and set(owners[0]["votes"]) == set(members[:2])
            and not owners[1]["won"],
            "wrong quorum",
        )
    winners = [w for w in owners if w["won"]]
    require(
        len(set(winners[0]["votes"])) >= 2
        and not set(owners[0]["votes"]) & set(owners[1]["votes"]),
        "inconsistent votes",
    )
    require(
        r["before"] == r["after"]
        and r["before"][0]
        and r["before"][1]
        and r["late"] == []
        and r["stopped"],
        "wrong recovery",
    )
    require(winners[0]["replacement"] != r["plan"]["source"], "not a replacement")


def run(r):
    network = made("network", "create", "--name", "private")
    disk = made(
        "disk",
        "from-image",
        "docker.io/library/python:3.13-alpine",
        "--name",
        "service",
    )
    vx("disk", "wait", disk)
    members = []
    r["volumes"] = []

    def create(d, name, *args, volume=None):
        return made(
            "machine",
            "create",
            d,
            "--name",
            name,
            "--net",
            f"eth0={network}",
            "--cpus",
            "1",
            "--memory",
            "256M",
            *(["--block", f"votes={volume}:/votes"] if volume else []),
            "--wait",
            "--",
            *args,
        )

    for i in range(3):
        other = made("disk", "copy", disk, "--name", f"voter{i}")
        vx("disk", "wait", other)
        volume = made("disk", "create", "128M", "--name", f"ballots{i}")
        vx("disk", "wait", volume)
        r["volumes"].append(volume)
        members.append(create(other, f"voter{i}", "sleep", "infinity", volume=volume))
    previous = holders()
    vm = create(disk, "service", "python3", "-c", SERVER)
    (pid,) = holders() - previous
    fd = os.pidfd_open(pid)

    def identity(machine):
        boot = vx(
            "machine", "exec", machine, "--", "cat", "/proc/sys/kernel/random/boot_id"
        ).strip()
        ram = vx(
            "machine",
            "exec",
            members[0],
            "--",
            "python3",
            "-c",
            "import socket,sys,hashlib;print(hashlib.sha256(socket.create_connection((sys.argv[1],8838),10).makefile('rb').read()).hexdigest())",
            address(machine),
        ).strip()
        return [boot, ram]

    r["before"] = identity(vm)
    r["plan"] = arm(Path("arm"), vm, members, network, info(vm)["on"])
    degraded = os.environ.get("MINORITY") == "yes"
    names = ("east",) if degraded else ("east", "west")
    if degraded:
        for member in members[1:]:
            vx("machine", "stop", member, "--force", "--wait")
    jobs = []
    try:
        for name in names:
            jobs.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "experiments.watch",
                        "watch",
                        "arm/state.json",
                        name,
                        "--seconds",
                        "90",
                    ],
                    text=True,
                    stdout=subprocess.PIPE,
                )
            )
        for _ in range(150):
            if all(Path(n, "watching").exists() for n in names):
                break
            time.sleep(0.1)
        else:
            raise TimeoutError("not watching")
        require(info(vm)["phase"] == "running" and pid in holders(), "wrong owner")
        t = time.monotonic_ns()
        signal.pidfd_send_signal(fd, signal.SIGKILL)
        if degraded:
            for _ in range(200):
                if Path("east/minority").exists():
                    break
                time.sleep(0.1)
            else:
                raise TimeoutError("missing minority observation")
            require(
                not Path("east/state.json").exists() and jobs[0].poll() is None,
                "minority created a machine",
            )
            r["minority"] = True
            vx("machine", "start", members[1], "--wait")
            vx(
                "machine",
                "exec",
                members[1],
                "--",
                "python3",
                "-c",
                "import sqlite3,os;print(os.listdir('/votes'));assert sqlite3.connect('file:/votes/nine-votes.sqlite?mode=ro',uri=True).execute('SELECT count(*) FROM grants').fetchone()==(1,)",
            )
        r["watchers"] = [json.loads(job.communicate(timeout=120)[0]) for job in jobs]
        require(all(job.returncode == 0 for job in jobs), "watcher failed")
        r["stopped"] = info(vm)["phase"] == "stopped"
        if degraded:
            from experiments.watch import watch

            r["watchers"].append(watch(r["plan"], Path("west"), 5))
        (winner,) = [w for w in r["watchers"] if w["won"]]
        r["after"] = identity(winner["replacement"])
        r["verified_ms"] = (time.monotonic_ns() - t) / 1e6
        r["late"] = votes(r["plan"], "late")
        audit(r)
        r["passed"] = True
    finally:
        os.close(fd)
        for job in jobs:
            job.kill()
            job.wait()


if __name__ == "__main__":
    report = {"passed": False}
    try:
        run(report)
    finally:
        Path("watch.json").write_text(json.dumps(report, indent=2))
