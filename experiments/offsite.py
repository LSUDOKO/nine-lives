"""Offline recovery of a SQLite queue on two independent disposable Virtax installations."""

import base64
import json
import os
import sys
from pathlib import Path

from experiments.fenced_point import info, require
from prove.lab import made, vx

BOOT = Path("/proc/sys/kernel/random/boot_id")
ARCHIVE = Path("backup")
DB = ARCHIVE / "queue.db"
MANIFEST = ARCHIVE / "manifest.json"
GUEST = """
import base64, json, sqlite3, sys
from pathlib import Path
path=Path('/tmp/queue.db')
if sys.argv[1]!="none":
    with path.open("xb") as f:
        f.write(base64.b64decode(sys.argv[1],validate=True))
db=sqlite3.connect(path)
db.execute("PRAGMA synchronous=FULL")
db.execute("CREATE TABLE IF NOT EXISTS queue(seq INTEGER PRIMARY KEY,amount INTEGER NOT NULL)")
out=[]
for seq,amount in json.loads(sys.argv[2]):
    with db:
        if db.execute("INSERT OR IGNORE INTO queue VALUES(?,?)",(seq,amount)).rowcount:
            out.append("applied")
        else:
            out.append("duplicate" if db.execute("SELECT amount FROM queue WHERE seq=?",(seq,)).fetchone()[0]==amount else "conflict")
rows=db.execute("SELECT * FROM queue ORDER BY seq").fetchall()
check=db.execute("PRAGMA integrity_check").fetchall()
db.close()
print(json.dumps([out,rows,check,base64.b64encode(path.read_bytes()).decode()]))
"""


def start():
    disk = made(
        "disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", "queue"
    )
    vx("disk", "wait", disk)
    return made(
        "machine",
        "create",
        disk,
        "--name",
        "queue",
        "--memory",
        "256M",
        "--cpus",
        "1",
        "--wait",
        "--",
        "sleep",
        "infinity",
    )


def apply(vm, commands, status, expected, snapshot=b""):
    raw = vx(
        "machine",
        "exec",
        vm,
        "--",
        "python3",
        "-c",
        GUEST,
        base64.b64encode(snapshot).decode() or "none",
        json.dumps(commands),
    )
    actual, rows, check, backup = json.loads(raw)
    require(
        actual == status and rows == expected and check == [["ok"]],
        "invalid transaction history",
    )
    return base64.b64decode(backup, validate=True)


def main(mode):
    epoch = BOOT.read_text().strip()
    run = os.environ["GITHUB_RUN_ID"]
    entries = [[i, i * 17] for i in range(1, 8)]
    if mode == "backup":
        ARCHIVE.mkdir()
        vm = start()
        DB.write_bytes(apply(vm, entries[:3], ["applied"] * 3, entries[:3]))
        apply(vm, entries[3:6], ["applied"] * 3, entries[:6])
        MANIFEST.write_text(
            json.dumps({"source": vm, "boot": epoch, "run": run, "acked": entries[:6]})
        )
        return
    m = json.loads(MANIFEST.read_text())
    require(m["run"] == run and m["acked"] == entries[:6], "wrong archive")
    if mode == "stop":
        require(m["boot"] == epoch, "wrong source")
        vx("machine", "stop", m["source"], "--force", "--wait")
        require(info(m["source"])["phase"] == "stopped", "unconfirmed stop")
        return
    require(mode == "restore" and m["boot"] != epoch, "requires a different runner")
    vm = start()
    apply(vm, [], [], entries[:3], DB.read_bytes())
    apply(
        vm,
        m["acked"][3:] + [[6, 102], [6, 999], entries[6]],
        ["applied"] * 3 + ["duplicate", "conflict", "applied"],
        entries,
    )
    apply(vm, [], [], entries)
    m.update(destination=vm, target_boot=epoch, ledger=entries, passed=True)
    Path("offsite.json").write_text(json.dumps(m, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
