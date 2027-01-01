"""Recompute the acknowledged prefix and exercise the guest's actual SQLite transaction."""

import gzip
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from experiments.linux.active import WRITER, audit


def pair(prefix=""):
    base = Path(__file__).resolve().parents[1] / "evidence/2027-01-01-active"
    for role in ("source", "destination"):
        with gzip.open(base / (prefix + role + ".json.gz")) as stream:
            yield json.load(stream)


class Active(unittest.TestCase):
    def test_receipts(self):
        for prefix in ("", "repeat-"):
            a, b = pair(prefix)
            audit(a, b)
            self.assertTrue(all(type(t) is int for t in b["latency_ns"]))
            self.assertEqual(len(b["states"]), len(b["latency_ns"]) + 6)

    def test_mutations(self):
        for fault in (
            "reply",
            "early",
            "boot",
            "ledger",
            "missing",
            "latency",
            "source",
            "checkpoint",
        ):
            a, b = pair()
            if fault == "reply":
                b["disk"][2][0][-1] += 1
            if fault == "early":
                b["after"] = len(b["states"]) - 1
            if fault == "boot":
                b["states"][-1][0] = "new"
            if fault == "ledger":
                b["disk"][1].pop()
            if fault == "missing":
                b["observed"] = "absent"
            if fault == "latency":
                b["latency_ns"].pop()
            if fault == "source":
                a["killed"] = False
            if fault == "checkpoint":
                b["checkpoint"].pop()
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                audit(a, b)

    def test_transaction_failure(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger"
            db = sqlite3.connect(path)
            self.addCleanup(db.close)
            db.executescript(
                "CREATE TABLE ledger(seq INTEGER PRIMARY KEY,epoch INTEGER,cents INTEGER);INSERT INTO ledger VALUES(1,1,17);"
            )
            script = WRITER.replace("/tmp/ledger", str(path))
            good = [2, 34, ["boot", "ram", 2, 2, 51]]
            invalid = [3, 51, ["boot", "ram", 2, 3, 103]]
            p = subprocess.run(
                [sys.executable, "-c", script],
                check=False,
                input=json.dumps(good) + "\n" + json.dumps(invalid) + "\n",
                capture_output=True,
                text=True,
                timeout=5,
            )
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("wrong transition", p.stderr)
            self.assertEqual(p.stdout.splitlines(), ["ready", json.dumps(good[-1])])
            self.assertEqual(
                db.execute("SELECT * FROM ledger ORDER BY seq").fetchall(),
                [(1, 1, 17), (2, 2, 34)],
            )
            self.assertEqual(db.execute("SELECT seq FROM replies").fetchall(), [(2,)])
