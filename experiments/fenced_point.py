"""Restore a disposable VM from Virtax memory and replay an acknowledged queue suffix."""

import argparse
import fcntl
import json
import os
import signal
import sqlite3
import subprocess
import sys
from pathlib import Path

from prove.lab import address, made, vx

CLIENT = """
import http.client, sys
conn = http.client.HTTPConnection(sys.argv[1], 7000, timeout=10)
conn.request('POST', '/', sys.argv[2])
print(conn.getresponse().read().decode())
"""


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


class Journal:
    """One durable writer outside the VM. A lost create response never authorizes a second create."""

    def __init__(self, file):
        self.db = sqlite3.connect(file, timeout=5)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1), phase TEXT, epoch INTEGER);
            INSERT OR IGNORE INTO state VALUES(1,'active',1);
            CREATE TABLE IF NOT EXISTS commands(seq INTEGER PRIMARY KEY, value INTEGER);
        """)

    def append(self, epoch, seq, value):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            phase, generation = self.db.execute(
                "SELECT phase,epoch FROM state"
            ).fetchone()
            require(phase == "active" and epoch == generation, "stale writer")
            require(seq == len(self.history()) + 1, "out of order")
            self.db.execute("INSERT INTO commands VALUES(?,?)", (seq, value))

    def history(self):
        return [
            list(row) for row in self.db.execute("SELECT * FROM commands ORDER BY seq")
        ]

    def transition(self, phase, epoch):
        new, step = {
            "active": ("frozen", 1),
            "frozen": ("creating", 0),
            "creating": ("validating", 0),
            "validating": ("active", 0),
        }[phase]
        with self.db:
            cursor = self.db.execute(
                "UPDATE state SET phase=?,epoch=epoch+? WHERE phase=? AND epoch=?",
                (new, step, phase, epoch),
            )
            require(cursor.rowcount == 1, "stale transition")


def info(vm):
    return json.loads(vx("machine", "get", vm, "--json"))


def restore(journal, original, disk, point, target, net):
    require(info(original)["phase"] == "stopped", "source still owns VM")
    journal.transition("frozen", 2)
    replica = made(
        "machine",
        "create",
        disk,
        "--point",
        point,
        "--name",
        "recovered",
        "--net",
        f"eth0={net}",
        "--wait",
        *(["--on", target] if target else []),
    )
    journal.transition("creating", 2)
    return replica


def client(observer, report):
    def request(ip, key, value, status, expected):
        token, seen, ledger = json.loads(
            vx(
                "machine",
                "exec",
                observer,
                "--",
                "python3",
                "-c",
                CLIENT,
                ip,
                json.dumps([key, value]),
            )
        )
        require(
            token
            and token == report.setdefault("token", token)
            and seen == status
            and (expected is None or ledger == expected),
            f"bad response at {key}",
        )

        return ledger

    return request


def run(args, report):
    journal = Journal(args.directory / "journal.sqlite")
    net = made("network", "create", "--name", "witness")
    disk = made(
        "disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", "source"
    )
    vx("disk", "wait", disk)
    other = made("disk", "copy", disk, "--name", "observer")
    vx("disk", "wait", other)

    def create(d, name, on, *cmd):
        return made(
            "machine",
            "create",
            d,
            "--name",
            name,
            "--cpus",
            "1",
            "--memory",
            "256M",
            "--net",
            f"eth0={net}",
            "--wait",
            *(["--on", on] if on else []),
            "--",
            *cmd,
        )

    source = create(
        disk,
        "source",
        args.source,
        "python3",
        "-c",
        Path(__file__).with_name("point_guest.py").read_text(),
    )
    observer = create(other, "observer", args.target, "sleep", "infinity")
    report.update(source=source, observer=observer, origin=info(source)["on"])
    request = client(observer, report)
    ip = address(source)
    for i in range(1, 7):
        journal.append(1, i, i * 17)
        request(ip, i, i * 17, "applied", journal.history())
        if i == 3:
            point = made("machine", "capture", source, "--name", "checkpoint")
            report["point"] = point
            vx("point", "wait", point)
    details = json.loads(vx("point", "get", point, "--json"))
    boot = details["disks"][0]["disk"]
    copy = made("disk", "copy", boot, "--name", "copy")
    vx("disk", "wait", copy)
    journal.transition("active", 1)
    try:
        restore(journal, source, copy, point, args.target, net)
    except RuntimeError as error:
        require(str(error) == "source still owns VM", "wrong refusal")
        report["refused_live"] = True
    else:
        raise RuntimeError("unsafe restore")
    vx("machine", "stop", source, "--force", "--wait")
    replica = restore(journal, source, copy, point, args.target, net)
    # Point restores require an explicit network attachment.
    report.update(restored=replica, destination=info(replica)["on"])
    require(
        replica != source
        and (
            not args.target
            or report["destination"] == args.target
            and report["origin"] == args.source
        ),
        "wrong placement",
    )
    journal.db.execute("CREATE TABLE attempts(prefix INTEGER)")
    journal.db.execute("CREATE TABLE recovery(context TEXT)")
    journal.db.execute("INSERT INTO recovery VALUES(?)", (json.dumps(report),))
    journal.db.commit()
    journal.db.close()
    child = [
        sys.executable,
        "-m",
        "experiments.fenced_point",
        str(args.directory),
        "--resume",
    ]
    faults = ["4", "5", "6", "publish", "append", "7"]
    for step in faults:
        result = subprocess.run(child + ["--interrupt", step], timeout=90, check=False)
        require(result.returncode == -signal.SIGKILL, "replayer did not crash")
    subprocess.run(child, timeout=120, check=True)
    report.update(json.loads((args.directory / "completed.json").read_text()))
    require(
        report["prefixes"] == [3, 4, 5, 6, 6, 6, 7] and report["passed"],
        "wrong resume points",
    )
    report["interruptions"] = faults


def checked_prefix(history, observed, phase):
    require(phase in ("validating", "active"), "unknown phase")
    require(
        len(history) in ((6,) if phase == "validating" else (6, 7)),
        "wrong journal length",
    )
    require(
        history == [[i, i * 17] for i in range(1, len(history) + 1)],
        "unexpected journal contents",
    )
    minimum = 3 if phase == "validating" else 6
    require(
        minimum <= len(observed) <= len(history)
        and observed == history[: len(observed)],
        "divergent replica",
    )
    return len(observed)


def resume(args):
    with (args.directory / "replay.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        replay(args)


def replay(args):
    def interrupt(step):
        if args.interrupt == str(step):
            os.kill(os.getpid(), signal.SIGKILL)

    journal = Journal(args.directory / "journal.sqlite")
    phase, epoch = journal.db.execute("SELECT phase,epoch FROM state").fetchone()
    require(epoch == 2, "wrong epoch")
    report = json.loads(
        journal.db.execute("SELECT context FROM recovery").fetchone()[0]
    )
    require(info(report["source"])["phase"] == "stopped", "lost fence")
    observer = report["observer"]
    ip = address(report["restored"])
    history = journal.history()

    request = client(observer, report)
    prefix = checked_prefix(history, request(ip, 0, 0, "read", None), phase)
    with journal.db:
        journal.db.execute("INSERT INTO attempts VALUES(?)", (prefix,))
    if phase == "validating":
        for i, value in history[3:]:
            request(
                ip,
                i,
                value,
                "duplicate" if i <= prefix else "applied",
                history[: max(i, prefix)],
            )
            interrupt(i)
        request(ip, 6, 999, "conflict", history)
        require(info(report["source"])["phase"] == "stopped", "lost fence")
        journal.transition("validating", 2)
        interrupt("publish")
    if len(history) == 6:
        journal.append(2, 7, 119)
        interrupt("append")
    request(ip, 7, 119, "duplicate" if prefix == 7 else "applied", journal.history())
    interrupt(7)
    prefixes = [
        row[0]
        for row in journal.db.execute("SELECT prefix FROM attempts ORDER BY rowid")
    ]
    report.update(entries=journal.history(), passed=True, prefixes=prefixes)
    (args.directory / "completed.json").write_text(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--source")
    parser.add_argument("--target")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--interrupt", choices=["4", "5", "6", "7", "publish", "append"]
    )
    args = parser.parse_args()
    if args.resume:
        resume(args)
        sys.exit(0)
    if (
        bool(args.source) != bool(args.target)
        or args.source
        and args.source == args.target
    ):
        parser.error("specify two different workers or neither")
    args.directory.mkdir()
    report = {"passed": False}
    try:
        run(args, report)
    finally:
        (args.directory / "report.json").write_text(json.dumps(report, indent=2))
