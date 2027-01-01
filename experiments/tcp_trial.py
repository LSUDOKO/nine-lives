"""Kill a stock Virtax VMM during a binary session between four KVM guests."""

import json
import os
import signal
import subprocess
import time
from pathlib import Path

from experiments.fenced_point import require
from prove.lab import address, alive, holders, made, vx

SERVER = """
import socket,sqlite3,struct
from pathlib import Path
db=sqlite3.connect('/tmp/ledger')
db.execute("PRAGMA synchronous=FULL")
db.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY,amount INTEGER)")
with socket.create_server(('0.0.0.0',7000)) as listener:
    conn,_=listener.accept()
    conn.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
    with conn.makefile('rb') as stream:
        while frame:=stream.read(8):
            i,value=struct.unpack('!II',frame)
            with db:
                db.execute("INSERT INTO orders VALUES(?,?)",(i,value))
            total=db.execute("SELECT SUM(amount) FROM orders").fetchone()[0]
            conn.sendall(struct.pack('!IQ',i,total))
            if i==30:
                Path('/tmp/inflight').touch()
import time
conn.shutdown(socket.SHUT_WR)
conn.close()
time.sleep(600)
"""
CLIENT = """
import json,socket,struct,sys,time
with socket.create_connection((sys.argv[1],8000),10) as sock, sock.makefile("rb") as stream:
    sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
    history=[]
    for i in range(1,301):
        t=time.monotonic_ns()
        sock.sendall(struct.pack('!II',i,17*i))
        seq,total=struct.unpack('!IQ',stream.read(12))
        history.append([seq,total,time.monotonic_ns()-t])
        time.sleep(.005)
    print(json.dumps([sock.getsockname(),history]))
"""
READ = """
import json,sqlite3
print(json.dumps(sqlite3.connect('/tmp/ledger').execute('SELECT * FROM orders ORDER BY id').fetchall()))
"""


def audit(r):
    require(
        len(set(r["machines"])) == 4 and r["dead"] is True and r["pid"] > 0,
        "missing failure",
    )
    require(
        r["orders"] == [[i, i * 17] for i in range(1, 301)], "wrong replica history"
    )
    require(
        len(r["answers"]) == 300
        and all(
            row[:2] == [i, 17 * i * (i + 1) // 2] and row[2] > 0
            for i, row in enumerate(r["answers"], 1)
        ),
        "client mismatch",
    )
    g = r["bridge"]
    require(
        g["sent"] == 3600 and 360 <= g["fence"] < 3600 and g["compared"] >= g["fence"],
        "missing midstream fence",
    )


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
    for name in ("standby", "edge", "buyer"):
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
            "1",
            "--memory",
            "256M",
            "--wait",
            "--",
            *args,
        )

    before = holders()
    a = create(0, "original", "python3", "-c", SERVER)
    (pid,) = holders() - before
    fd = os.pidfd_open(pid)
    b = create(1, "standby", "python3", "-c", SERVER)
    gateway = create(2, "edge", "sleep", "infinity")
    buyer = create(3, "buyer", "sleep", "infinity")
    r.update(pid=pid, machines=[a, b, gateway, buyer])

    def start(vm, code, *args):
        return subprocess.Popen(
            ["vx", "machine", "exec", vm, "--", "python3", "-c", code, *args],
            text=True,
            stdout=subprocess.PIPE,
        )

    edge = start(
        gateway,
        Path(__file__).with_name("tcp_guard.py").read_text(),
        "--listen",
        "0.0.0.0:8000",
        "--primary",
        address(a) + ":7000",
        "--replica",
        address(b) + ":7000",
        "--timeout",
        "0.045",
    )
    try:
        time.sleep(1)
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
        audit(r)
        r["passed"] = True
    finally:
        edge.kill()
        edge.wait()


if __name__ == "__main__":
    record = {"passed": False}
    try:
        run(record)
    finally:
        Path("binary.json").write_text(json.dumps(record))
