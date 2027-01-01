"""Isolated one-writer fixture. State and the listener survive a Virtax fork."""

import hashlib
import json
import os
import secrets
import socket
import sqlite3
from pathlib import Path


def upgrade(db, reject):
    """Replace the representation in one DDL transaction, including rollback."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE payments(id INTEGER PRIMARY KEY, cents INTEGER NOT NULL CHECK(cents>0))"
        )
        db.execute("INSERT INTO payments SELECT id,amount FROM orders")
        db.execute("DROP TABLE orders")
        if reject:
            db.execute("INSERT INTO payments VALUES(-1,0)")
        db.execute("PRAGMA user_version=2")


def version(db):
    return db.execute("PRAGMA user_version").fetchone()[0]


def table(db):
    return {1: "orders", 2: "payments"}[version(db)]


def rows(db):
    return db.execute(f"SELECT * FROM {table(db)} ORDER BY id").fetchall()


def apply(db, i, value):
    with db:
        db.execute("BEGIN IMMEDIATE")
        name = table(db)
        last = db.execute(f"SELECT coalesce(max(id),0) FROM {name}").fetchone()[0]
        if i != last + 1 or value <= 0:
            raise ValueError("bad sequence")
        db.execute(f"INSERT INTO {name} VALUES(?,?)", (i, value))
    return [i, sum(v for _, v in rows(db))]


def run():
    token = secrets.token_hex(32)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    db = sqlite3.connect("/tmp/regrow")
    db.executescript(
        "PRAGMA synchronous=FULL; CREATE TABLE orders(id INTEGER PRIMARY KEY, amount INTEGER); PRAGMA user_version=1;"
    )

    def state():
        items = rows(db)
        return [
            boot,
            token,
            version(db),
            len(items),
            hashlib.sha256(json.dumps(items).encode()).hexdigest(),
            len(os.sched_getaffinity(0)),
        ]

    with socket.create_server(("0.0.0.0", 7000)) as server:
        Path("/tmp/serving").touch()
        while True:
            conn, _ = server.accept()
            with conn, conn.makefile("rb") as stream:
                conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                for line in stream:
                    op, *args = json.loads(line)
                    if op == "state":
                        reply = state()
                    elif op == "ledger":
                        reply = [
                            db.execute("PRAGMA integrity_check").fetchone()[0],
                            rows(db),
                        ]
                    elif op == "bad":
                        try:
                            upgrade(db, True)
                        except sqlite3.IntegrityError:
                            reply = state()
                        else:
                            raise RuntimeError("unsafe conversion")
                    elif op == "upgrade":
                        upgrade(db, False)
                        reply = state()
                    elif op == "put":
                        reply = apply(db, *args)
                        marker = Path("/tmp/stop-at")
                        if marker.exists() and int(marker.read_text()) == args[0]:
                            Path("/tmp/committed").write_text(
                                json.dumps(["pending", *reply])
                            )
                            # Simulate a hung writer after commit, before send.
                            import threading

                            threading.Event().wait()
                    else:
                        raise ValueError(op)
                    conn.sendall(json.dumps(reply).encode() + b"\n")


if __name__ == "__main__":
    run()
