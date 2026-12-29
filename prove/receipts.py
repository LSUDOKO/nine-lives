"""Guest workload for ./try. Use a fresh directory for each run."""
import os
import secrets
import sqlite3
import sys
import time
from pathlib import Path


def write():
    db = sqlite3.connect("receipts.db")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    db.execute("CREATE TABLE receipts(id INTEGER PRIMARY KEY, writer TEXT NOT NULL, cents INTEGER NOT NULL)")
    writer = secrets.token_hex(8)
    for number in range(1, 100001):
        with db:
            db.execute("INSERT INTO receipts VALUES (?, ?, ?)", (number, writer, number * 7))
        time.sleep(0.01)
    while True:  # Bound disk usage if the demo is left running.
        time.sleep(3600)


def inspect():
    db = sqlite3.connect("file:receipts.db?mode=ro", uri=True)
    db.execute("BEGIN")
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        sys.exit("SQLite integrity check failed")
    count, first, last, writers, writer, wrong = db.execute("""
        SELECT count(*), min(id), max(id), count(DISTINCT writer), min(writer),
               sum(cents != id * 7) FROM receipts
    """).fetchone()
    if not count or first != 1 or count != last or writers != 1 or wrong:
        sys.exit("missing or inconsistent receipts")
    print(Path("/proc/sys/kernel/random/boot_id").read_text().strip(), writer, count)


if __name__ == "__main__":
    os.chdir(sys.argv[2])
    if sys.argv[1] == "write":
        write()
    else:
        inspect()
