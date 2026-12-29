#!/usr/bin/env python3
"""Read-only application check for the receipt service. Runs inside the guest."""
import sqlite3
import time
from contextlib import closing


def progress(path="/var/tmp/receipts.db", timeout=3.0):
    deadline = time.monotonic() + timeout
    with closing(sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=timeout)) as db:
        def latest():
            return db.execute("SELECT id, writer, cents FROM receipts ORDER BY id DESC LIMIT 1").fetchone()

        first = latest()
        if not first or first[0] < 1 or first[2] != first[0] * 7:
            return False
        while time.monotonic() < deadline:
            time.sleep(0.025)
            row = latest()
            if not row or row[1] != first[1] or row[2] != row[0] * 7 or row[0] < first[0]:
                return False
            if row[0] > first[0]:
                return True
    return False


if __name__ == "__main__":
    raise SystemExit(0 if progress() else 1)
