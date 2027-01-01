"""Two KVM installations, a single TCP session and an unannounced Virtax stack loss."""

import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

from experiments.fenced_point import require
from experiments.gate import Gate
from experiments.offsite import start
from prove.lab import holders, vx

GUEST = """
import sqlite3,sys,json
db=sqlite3.connect('/tmp/ledger')
db.execute('PRAGMA synchronous=FULL')
db.execute('CREATE TABLE IF NOT EXISTS ledger(seq INTEGER PRIMARY KEY,epoch INTEGER,cents INTEGER)')
epoch,seq,amount=json.loads(sys.argv[1])
with db:
    last,term=db.execute('SELECT coalesce(max(seq),0),coalesce(max(epoch),1) FROM ledger').fetchone()
    if seq!=last+1 or epoch<term: raise ValueError('stale')
    db.execute('INSERT INTO ledger VALUES(?,?,?)',(seq,epoch,amount))
print(json.dumps(db.execute('SELECT * FROM ledger ORDER BY seq').fetchall()))
"""


def transport(op, key, data=None, seconds=180):
    folder = Path("mail") / key
    folder.mkdir(parents=True)
    path = folder / "frame.json"
    if op == "send":
        path.write_text(json.dumps(data))
    result = subprocess.run(
        ["node", "experiments/relay/mail.mjs", op, key, str(seconds)],
        timeout=seconds + 60,
        check=False,
    )
    if result.returncode == 42 and op == "receive":
        raise TimeoutError(key)
    if result.returncode:
        raise RuntimeError("transport error")
    return json.loads(path.read_text())


def transact(vm, epoch, seq, payload):
    require(payload == str(seq * 17).encode(), "wrong input")
    args = json.dumps([epoch, seq, int(payload)])
    return (
        vx("machine", "exec", vm, "--", "python3", "-c", GUEST, args).strip().encode()
    )


def cut():
    require(
        os.geteuid() == 0
        and os.environ.get("GITHUB_ACTIONS") == "true"
        and os.environ.get("ROLE") == "source",
        "only on the source lab runner",
    )
    roots = Path("/sys/fs/cgroup/system.slice")
    groups = [
        p
        for p in roots.glob("virtax*.service")
        if (p / "cgroup.procs").read_text().strip()
    ]
    pids = {
        int(pid) for p in groups for pid in (p / "cgroup.procs").read_text().split()
    }
    vmm = holders()
    require(vmm and vmm <= pids, "missing lab VMM")
    names = sorted(Path(f"/proc/{pid}/comm").read_text().strip() for pid in pids)
    for group in groups:
        (group / "cgroup.kill").write_text("1")
    for _ in range(100):
        if not any(Path(f"/proc/{pid}").exists() for pid in pids):
            Path("loss.json").write_text(
                json.dumps({"processes": names, "monitors": sorted(vmm)})
            )
            return
        time.sleep(0.05)
    raise RuntimeError("unconfirmed loss")


def source(vm, report):
    fail = 4 + secrets.randbelow(3)
    transport("send", "ready-0", report)
    for seq in range(1, fail + 1):
        frame = transport("receive", f"ask-{seq}")
        require(frame == [1, seq, str(17 * seq)], "bad frame")
        reply = transact(vm, 1, seq, frame[2].encode()).decode()
        report["committed"] = json.loads(reply)
        if seq == fail:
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
            report["loss"] = json.loads(Path("loss.json").read_text())
            return
        transport("send", f"reply-{seq}", [1, seq, reply])


def destination(vm, report):
    upstream = transport("receive", "ready-0", seconds=480)
    require(
        upstream["boot"] != report["boot"] and upstream["machine"] != vm,
        "same instance",
    )
    report.update(upstream=upstream, receipts=[], elapsed_ms=[])

    def primary(epoch, seq, data):
        try:
            transport("send", f"ask-{seq}", [epoch, seq, data.decode()])
        except TimeoutError as e:
            raise RuntimeError("publish failed") from e
        e, n, result = transport("receive", f"reply-{seq}", seconds=25)
        require((e, n) == (epoch, seq), "stale reply")
        return result.encode()

    def replica(epoch, seq, data):
        return transact(vm, epoch, seq, data)

    gate = Gate("output.sqlite")
    try:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            with (
                socket.create_connection(listener.getsockname(), timeout=90) as client,
                listener.accept()[0] as edge,
            ):
                report["client"] = client.getsockname()
                with edge.makefile("rb") as incoming, client.makefile("rb") as received:
                    for i in range(1, 10):
                        then = time.monotonic_ns()
                        client.sendall(f"{17 * i}\n".encode())
                        reply = gate.submit(
                            incoming.readline().strip(), primary, replica
                        )
                        edge.sendall(reply + b"\n")
                        report["receipts"].append(json.loads(received.readline()))
                        report["elapsed_ms"].append((time.monotonic_ns() - then) / 1e6)
                        require(
                            client.getsockname() == tuple(report["client"]),
                            "client changed",
                        )
        report["epochs"] = [
            r[0] for r in gate.db.execute("SELECT epoch FROM frames ORDER BY seq")
        ]
        require(2 in report["epochs"], "no takeover")
    finally:
        gate.close()


def audit(a, b):
    require(
        a["passed"]
        and b["passed"]
        and a["boot"] != b["boot"]
        and b["upstream"]["machine"] == a["machine"]
        and b["upstream"]["boot"] == a["boot"],
        "identity",
    )
    k = len(a["committed"])
    require(
        k in (4, 5, 6)
        and a["loss"]["monitors"]
        and "virtax-vmm" in a["loss"]["processes"],
        "missing failure",
    )
    require(
        b["epochs"] == [1] * (k - 1) + [2] * (10 - k), "premature or repeated takeover"
    )
    ledger = [[i, 1 if i <= k else 2, i * 17] for i in range(1, 10)]
    require(
        a["committed"] == ledger[:k]
        and b["receipts"] == [ledger[:i] for i in range(1, 10)],
        "loss, duplicate or divergence",
    )
    return k


if __name__ == "__main__":
    if sys.argv[1:] == ["cut"]:
        cut()
    elif len(sys.argv) == 3:
        print(
            "First withheld reply",
            audit(*(json.loads(Path(p).read_text()) for p in sys.argv[1:])),
        )
    else:
        role = os.environ["ROLE"]
        record = {
            "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
            "passed": False,
        }
        try:
            record["machine"] = start()
            {"source": source, "destination": destination}[role](
                record["machine"], record
            )
            record["passed"] = True
        finally:
            Path(role + ".json").write_text(json.dumps(record, indent=2))
