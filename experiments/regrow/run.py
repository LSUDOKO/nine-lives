"""Disposable Virtax KVM proof of automatic re-protection after a second loss."""

import hashlib
import json
import os
import signal
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiments.fenced_point import info, require
from experiments.rescue import boot_disk, capture
from experiments.standby import prepare
from experiments.tcp_trial import CLIENT
from prove.lab import address, alive, holders, made, vx

BASE = Path(__file__).parent


def audit(r):
    require(len(set(r["machines"])) == 6 and len(set(r["points"])) == 3, "placement")
    require(
        len(r["dead"]) == 2
        and len(set(r["dead"])) == 2
        and r["resize"] == [3, 1, 1] * 2,
        "recovery",
    )
    history = [[i, i * 17] for i in range(1, 301)]
    require(r["ledger"] == history and len(r["answers"]) == 300, "history")
    for i, row in enumerate(r["answers"], 1):
        require(row[:2] == [i, 17 * i * (i + 1) // 2] and row[2] > 0, "client")

    def match(state, n, v):
        digest = hashlib.sha256(json.dumps(history[:n]).encode()).hexdigest()
        require(state[:5] == r["initial"][:2] + [v, n, digest], "state mismatch")

    match(r["initial"], 0, 1)
    require(len(r["rounds"]) == 2 and len(r["final"]) == 2, "incomplete")
    for stage, i in zip(r["rounds"], (50, 175)):
        require(
            stage["pending"] == ["pending", i, i * (i + 1) * 17 // 2]
            and stage["join"] == i + 32,
            "wrong cut",
        )
        version = 1 if i == 50 else 2
        match(stage["checkpoint"], i, version)
        old, left, right = stage["pair"]
        match(old, i, version)
        match(left, i + 32, version)
        match(right, i + 32, 2)
    match(r["final"][0], 300, 2)
    match(r["final"][1], 300, 2)
    return max(t for _, _, t in r["answers"]) / 1e6


def resize(vm, n, r):
    vx("machine", "resize", vm, "--cpus", str(n))
    for _ in range(60):
        if int(vx("machine", "exec", vm, "--", "nproc").strip()) == n:
            r["resize"].append(n)
            return
        time.sleep(0.2)
    raise RuntimeError("CPU count")


def fork(state, net):
    copy = made("disk", "copy", boot_disk(state))
    vx("disk", "wait", copy)
    require(copy != state["disk"], "shared disk")
    return made(
        "machine",
        "create",
        copy,
        "--point",
        state["point"],
        "--net",
        f"eth0={net}",
        "--wait",
    )


def arm(vm, seq):
    vx(
        "machine",
        "exec",
        vm,
        "--",
        "python3",
        "-c",
        "from pathlib import Path;import sys;Path('/tmp/stop-at').write_text(sys.argv[1])",
        str(seq),
    )


def run(r):
    net = made("network", "create", "--name", "private")
    disk = made(
        "disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", "source"
    )
    vx("disk", "wait", disk)

    def create(name):
        d = made("disk", "copy", disk)
        vx("disk", "wait", d)
        return made(
            "machine",
            "create",
            d,
            "--name",
            name,
            "--net",
            f"eth0={net}",
            "--memory",
            "256M",
            "--cpus",
            "1",
            "--wait",
            "--",
            "sleep",
            "infinity",
        )

    gateway, buyer = create("edge"), create("buyer")
    base = holders()
    a = made(
        "machine",
        "create",
        disk,
        "--name",
        "ledger",
        "--net",
        f"eth0={net}",
        "--memory",
        "256M",
        "--cpus",
        "1",
        "--most-cpus",
        "3",
        "--wait",
        "--",
        "python3",
        "-c",
        (BASE / "service.py").read_text(),
    )
    (pid,) = holders() - base
    vx(
        "machine",
        "exec",
        a,
        "--",
        "sh",
        "-ec",
        "until test -e /tmp/serving;do sleep .1;done",
    )
    base = holders()
    first = prepare(Path("initial"), a, net)
    b = first["standby"]
    (nextpid,) = holders() - base
    r.update(
        machines=[gateway, buyer, a, b],
        points=[first["point"]],
        rounds=[],
        resize=[],
        dead=[],
    )
    arm(a, 50)
    edge = subprocess.Popen(
        [
            "vx",
            "machine",
            "exec",
            gateway,
            "--no-terminal",
            "--input",
            "--",
            "python3",
            "-u",
            "-c",
            (BASE / "edge.py").read_text(),
            address(a),
            address(b),
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    client = None
    with ThreadPoolExecutor(1) as pool:
        try:
            for line in edge.stdout:
                op, *args = json.loads(line)
                print(op, flush=True)
                result = True
                if op == "open":
                    r["initial"] = args[0]
                    client = subprocess.Popen(
                        [
                            "vx",
                            "machine",
                            "exec",
                            buyer,
                            "--",
                            "python3",
                            "-c",
                            CLIENT.replace("8000),10", "8000),120"),
                            address(gateway),
                        ],
                        stdout=subprocess.PIPE,
                        text=True,
                    )
                elif op == "cut":
                    (i,) = args
                    pending = json.loads(
                        vx("machine", "exec", a, "--", "cat", "/tmp/committed")
                    )
                    require(
                        pending == ["pending", i, i * (i + 1) * 17 // 2],
                        "unexpected failure",
                    )
                    stage = {"pending": pending}
                    r["rounds"].append(stage)
                    fd = os.pidfd_open(pid)
                    try:
                        require(
                            pid in holders() and info(a)["phase"] == "running",
                            "wrong monitor",
                        )
                        signal.pidfd_send_signal(fd, signal.SIGKILL)
                    finally:
                        os.close(fd)
                    for _ in range(100):
                        if not alive(pid):
                            break
                        time.sleep(0.02)
                    require(not alive(pid), "monitor survived")
                    r["dead"].append(pid)
                elif op == "checkpoint":
                    stage["checkpoint"] = args[0]
                    resize(b, 3, r)
                    state = capture(Path(f"rebuild-{i}"), b)
                    r["points"].append(state["point"])
                    base = holders()
                    task = pool.submit(fork, state, net)
                    result = address(b)
                elif op == "join":
                    stage["join"] = args[0]
                    c = task.result(timeout=150)
                    r["machines"].append(c)
                    (fresh,) = holders() - base
                    result = address(c)
                elif op == "verified":
                    stage["pair"] = args
                    resize(b, 1, r)
                    resize(c, 1, r)
                    a, b, pid, nextpid = b, c, nextpid, fresh
                    if len(r["dead"]) == 1:
                        arm(a, 175)
                elif op == "done":
                    r["ledger"], *r["final"] = args
                else:
                    raise ValueError(op)
                print(json.dumps(result), file=edge.stdin, flush=True)
            require(edge.wait() == 0, "gateway failed")
            r["peer"], r["answers"] = json.loads(client.communicate(timeout=15)[0])
            require(client.returncode == 0, "client failed")
            r["max_ms"] = audit(r)
            r["passed"] = True
        finally:
            for p in (client, edge):
                if p:
                    p.kill()
                    p.wait()


if __name__ == "__main__":
    record = {"passed": False}
    try:
        run(record)
    finally:
        Path("regrow.json").write_text(json.dumps(record))
