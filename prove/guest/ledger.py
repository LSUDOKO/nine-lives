"""Two ends of a deterministic SQLite experiment. The caller controls each pause."""
from contextlib import closing
import json
import secrets
import socket
import sqlite3
import sys
import time
from pathlib import Path

# In order, a control, a rollback, and both sides of commit for each kind of handoff.
CASES = (("control", "committed"), ("kill", "rollback"), ("kill", "debit"),
         ("kill", "committed"), ("renew", "debit"), ("renew", "committed"))


def require(condition, why):
    if not condition:
        raise RuntimeError(why)


def send(conn, value):
    conn.sendall(json.dumps(value).encode() + b"\n")


def snapshot(path):
    # Use an independent reader, including while the writer holds an open transaction.
    reader = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        reader.execute("BEGIN")
        require(reader.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "integrity check")
        return dict(balances=[v for v, in reader.execute("SELECT cents FROM accounts ORDER BY id")],
                    receipts=[list(r) for r in reader.execute("SELECT id, cents FROM receipts ORDER BY id")])
    finally:
        reader.close()


def serve(listener, path):
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        run_writer(db, listener, path)


def run_writer(db, listener, path):
    require(db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",), "WAL unavailable")
    db.executescript("""
        PRAGMA synchronous=FULL;
        CREATE TABLE accounts(id INTEGER PRIMARY KEY, cents INTEGER NOT NULL);
        INSERT INTO accounts VALUES(1, 10000), (2, 0);
        CREATE TABLE receipts(id INTEGER PRIMARY KEY, cents INTEGER NOT NULL);
    """)
    token = secrets.token_hex(12)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    conn, _ = listener.accept()
    with conn, conn.makefile("rb") as requests:
        conn.settimeout(90)
        for number, (_, phase) in enumerate(CASES, 1):
            amount = 17 * number
            require(json.loads(requests.readline()) == [number, amount], "unexpected transfer")
            db.execute("BEGIN IMMEDIATE")
            db.execute("UPDATE accounts SET cents=cents-? WHERE id=1", (amount,))

            def finish():
                db.execute("UPDATE accounts SET cents=cents+? WHERE id=2", (amount,))
                db.execute("INSERT INTO receipts VALUES(?,?)", (number, amount))
                db.commit()

            if phase == "committed":
                finish()
            send(conn, [token, boot, number, phase, snapshot(path)])
            require(json.loads(requests.readline()) == ["release", number], "bad release")
            if phase == "rollback":
                db.rollback()
            elif phase == "debit":
                finish()
            send(conn, [token, boot, number, snapshot(path)])
        db.close()
        send(conn, snapshot(path))
    # Keep PID 1 alive until the client has returned its verdict.
    if __name__ == "__main__":
        time.sleep(600)


def expected(receipts):
    total = sum(row[1] for row in receipts)
    return dict(balances=[10000 - total, total], receipts=receipts.copy())


def observe(host, port, pause):
    receipts, identity = [], None
    with socket.create_connection((host, port), 20) as conn, conn.makefile("rb") as replies:
        conn.settimeout(60)
        for number, (action, phase) in enumerate(CASES, 1):
            transfer = [number, number * 17]
            send(conn, transfer)
            token, boot, seq, actual, visible = json.loads(replies.readline())
            identity = identity or [token, boot]
            require([token, boot] == identity and (seq, actual) == (number, phase), "session changed")
            if phase == "committed":
                receipts.append(transfer)
            require(visible == expected(receipts), "incorrect transaction visibility")
            pause(number, action, phase)
            send(conn, ["release", number])
            if phase == "debit":
                receipts.append(transfer)
            require(json.loads(replies.readline()) == [*identity, number, expected(receipts)],
                    "wrong receipt or balance after release")
        final = json.loads(replies.readline())
        require(final == expected(receipts), "ledger changed after closing the writer")
        return dict(boot=identity[1], session=identity[0], **final)


def wait_for_host(number, action, phase):
    print(json.dumps([number, action, phase]), flush=True)
    until = time.monotonic() + 60
    while not Path(f"/tmp/release-{number}").exists():
        require(time.monotonic() < until, "host did not release transaction")
        time.sleep(0.02)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        with socket.create_server(("0.0.0.0", 7000)) as sock:
            serve(sock, "/var/tmp/ledger.db")
    else:
        print(json.dumps(observe(sys.argv[1], 7000, wait_for_host)), flush=True)
