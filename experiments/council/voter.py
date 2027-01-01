"""A fixed-membership, crash-recoverable Paxos acceptor. Run inside a Virtax guest."""

import json
import sqlite3
import sys


def vote(db, phase, slot, ballot, value=None):
    if phase not in ("prepare", "accept") or min(slot, ballot) < 1:
        raise ValueError("invalid ballot")
    if phase == "accept" and value is None:
        raise ValueError("missing value")
    db.execute("PRAGMA synchronous=FULL")
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS votes(slot INTEGER PRIMARY KEY,promise INTEGER,accepted INTEGER,body TEXT)"
        )
        db.execute("INSERT OR IGNORE INTO votes VALUES(?,0,0,'null')", (slot,))
        promised, accepted, body = db.execute(
            "SELECT promise,accepted,body FROM votes WHERE slot=?", (slot,)
        ).fetchone()
        old = json.loads(body)
        if ballot < promised or (
            phase == "accept"
            and (ballot != promised or (accepted == ballot and old != value))
        ):
            return [False, slot, promised, accepted, old]
        if phase == "accept":
            accepted, old = ballot, value
        db.execute(
            "UPDATE votes SET promise=?,accepted=?,body=? WHERE slot=?",
            (ballot, accepted, json.dumps(old), slot),
        )
    return [True, slot, ballot, accepted, old]


if __name__ == "__main__":
    print(json.dumps(vote(sqlite3.connect("/tmp/votes.db"), *json.loads(sys.argv[1]))))
