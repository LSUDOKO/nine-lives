"""Isolated deterministic service on a warm copy of a Virtax Linux point."""

import json
import os
import signal
import subprocess
from pathlib import Path

from experiments.fenced_point import require
from experiments.standby import prepare
from experiments.tcp_trial import CLIENT, READ, SERVER
from experiments.tcp_trial import audit as binary_audit
from prove.lab import address, alive, holders, made, vx

TOKEN = """import secrets,socket,threading
token=secrets.token_hex(32).encode()
def identity():
    with socket.create_server(('127.0.0.1',7010)) as server:
        while True:
            peer,_=server.accept()
            with peer: peer.sendall(token)
threading.Thread(target=identity,daemon=True).start()
"""
IDENTITY = """import json,pathlib,socket,time
for _ in range(200):
    try:
        with socket.create_connection(('127.0.0.1',7010),1) as peer:
            token=peer.makefile('rb').read(64).decode()
            if len(token)==64: break
    except OSError: pass
    time.sleep(.05)
else: raise TimeoutError('RAM identity unavailable')
print(json.dumps([pathlib.Path('/proc/sys/kernel/random/boot_id').read_text().strip(),token]))
"""


def audit(r):
    binary_audit(r)
    require(
        r["original"] == r["clone"] == r["survivor"] and all(r["original"]),
        "changed identity",
    )
    require(r["point"] and r["copy"] != r["disk"], "missing disk fork")
    require(
        len(r["load"]) == 3
        and all(len(row) == 3 and min(row) > 0 for row in r["load"])
        and all(a < b for a, b in zip(*r["load"][1:])),
        "pressure stalled",
    )
    pos, rem = divmod(r["bridge"]["fence"], 12)
    require(not rem and pos >= 30 and pos < 300, "invalid response boundary")
    times = [row[2] for row in r["answers"]]
    return {
        "first_unmatched": pos + 1,
        "crossing_ms": times[pos] / 1e6,
        "max_ms": max(times) / 1e6,
        "over_100": sum(t >= 100000000 for t in times),
    }


def inspect_guest(vm, code):
    return json.loads(vx("machine", "exec", vm, "--", "python3", "-c", code))


LOAD = "import time,pathlib; p=pathlib.Path('/tmp/progress');exec('while not p.exists(): time.sleep(.01)');print(p.read_text())"


READY = """import time
for _ in range(500):
    if any(line.split()[1].endswith(':1F40') and line.split()[3]=='0A' for line in open('/proc/net/tcp').readlines()[1:]):break
    time.sleep(.02)
else: raise TimeoutError('gateway not listening')
"""


def run(r):
    net = made("network", "create", "--name", "binary")
    disk = made(
        "disk",
        "from-image",
        "docker.io/library/python:3.13-alpine",
        "--name",
        "original",
    )
    vx("disk", "wait", disk)
    disks = [disk]
    for name in ("edge", "buyer"):
        disks.append(made("disk", "copy", disk, "--name", name))
        vx("disk", "wait", disks[-1])

    def create(i, name, *args):
        return made(
            "machine",
            "create",
            disks[i],
            "--name",
            name,
            "--net",
            f"eth0={net}",
            "--cpus",
            "4" if i == 0 else "1",
            "--memory",
            "256M",
            "--wait",
            "--",
            *args,
        )

    before = holders()
    pressure = Path("benchmarks/pressure.py").read_text()
    a = create(0, "original", "python3", "-c", TOKEN + SERVER)
    (pid,) = holders() - before
    fd = os.pidfd_open(pid)
    r["original"] = inspect_guest(a, IDENTITY)
    state = prepare(Path("warm"), a, net)
    r.update(
        point=state["point"],
        disk=state["disk"],
        copy=state["copy"],
        origin=state["origin"],
        destination=state["destination"],
    )
    b = state["standby"]
    r["clone"] = inspect_guest(b, IDENTITY)
    require(r["clone"] == r["original"] and address(a) != address(b), "invalid fork")
    gateway = create(1, "edge", "sleep", "infinity")
    buyer = create(2, "buyer", "sleep", "infinity")
    r.update(pid=pid, machines=[a, b, gateway, buyer])

    def start(vm, code, *args):
        return subprocess.Popen(
            ["vx", "machine", "exec", vm, "--", "python3", "-c", code, *args],
            text=True,
            stdout=subprocess.PIPE,
        )

    stress = [start(v, pressure + "\nimport time;time.sleep(180)") for v in (a, b)]
    r["load"] = [inspect_guest(v, LOAD) for v in (a, b)]
    edge = start(
        gateway,
        Path(__file__).with_name("tcp_guard.py").read_text(),
        "--preconnect",
        "--listen",
        "0.0.0.0:8000",
        "--primary",
        address(a) + ":7000",
        "--replica",
        address(b) + ":7000",
        "--timeout",
        "0.035",
    )
    try:
        # Check LISTEN without consuming the single client connection.
        vx("machine", "exec", gateway, "--", "python3", "-c", READY)
        r["preconnected"] = True
        buyer_proc = start(buyer, CLIENT, address(gateway))
        try:
            vx(
                "machine",
                "exec",
                a,
                "--",
                "python3",
                "-c",
                "import time,pathlib\nfor _ in range(300):\n if pathlib.Path('/tmp/inflight').exists(): break\n time.sleep(.01)\nelse: raise TimeoutError()",
            )
            require(pid in holders(), "lost source identity")
            signal.pidfd_send_signal(fd, signal.SIGKILL)
            os.close(fd)
            r["client"], r["answers"] = json.loads(
                buyer_proc.communicate(timeout=60)[0]
            )
            require(buyer_proc.returncode == 0, "client failed")
        finally:
            buyer_proc.kill()
            buyer_proc.wait()
        r["bridge"] = json.loads(edge.communicate(timeout=30)[0])
        require(edge.returncode == 0, "gateway failed")
        r["orders"] = json.loads(vx("machine", "exec", b, "--", "python3", "-c", READ))
        r["dead"] = not alive(pid)
        r["survivor"] = inspect_guest(b, IDENTITY)
        r["load"].append(inspect_guest(b, LOAD))
        r["latency"] = audit(r)
        print(r["latency"])
        r["passed"] = True
    finally:
        for p in stress:
            p.kill()
            p.wait()
        edge.kill()
        edge.wait()


if __name__ == "__main__":
    record = {"passed": False}
    try:
        run(record)
    finally:
        Path("warm.json").write_text(json.dumps(record))
