"""One stable client endpoint, two isolated deterministic backends.

The gate is the only allowed path for outputs. Each backend must durably
apply (epoch, sequence, payload) before returning an identical byte response.
Timeout permanently excludes the old primary for this session.
"""

import fcntl
import sqlite3
from pathlib import Path


class Gate:
    def __init__(self, path):
        self.lock = Path(str(path) + ".lock").open("a")  # noqa: SIM115 - held until Gate.close()
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.db = sqlite3.connect(path)
        except BaseException:
            self.lock.close()
            raise
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS frames(seq INTEGER PRIMARY KEY,epoch INTEGER,request BLOB,reply BLOB)"
        )
        self.db.commit()

    def close(self):
        self.db.close()
        self.lock.close()

    def next_frame(self):
        row = self.db.execute(
            "SELECT seq,epoch,reply FROM frames ORDER BY seq DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return 1, 1
        seq, epoch, reply = row
        if reply is None:
            raise RuntimeError("unresolved frame, reconcile before serving")
        return seq + 1, epoch

    def submit(self, data, primary, replica):
        if type(data) is not bytes or not 0 < len(data) <= 65536:
            raise ValueError("bad request")
        seq, epoch = self.next_frame()
        with self.db:
            self.db.execute("INSERT INTO frames VALUES(?,?,?,NULL)", (seq, epoch, data))
        # Stage the replica first. An unavailable replica blocks the request.
        saved = replica(epoch, seq, data)
        if type(saved) is not bytes or not 0 < len(saved) <= 65536:
            raise RuntimeError("invalid replica output")
        if epoch == 1:
            try:
                actual = primary(epoch, seq, data)
            except (TimeoutError, ConnectionError):
                epoch = 2
            else:
                if type(actual) is not bytes or actual != saved:
                    raise RuntimeError("replica disagreement")
        with self.db:
            self.db.execute(
                "UPDATE frames SET epoch=?,reply=? WHERE seq=?", (epoch, saved, seq)
            )
        return saved
