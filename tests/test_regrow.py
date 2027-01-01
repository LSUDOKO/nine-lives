import gzip
import json
import sqlite3
import unittest
from pathlib import Path

from experiments.regrow.run import audit
from experiments.regrow.service import apply, rows, upgrade, version


class Conversion(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript(
            "CREATE TABLE orders(id INTEGER PRIMARY KEY, amount INTEGER); PRAGMA user_version=1;"
        )
        for i in range(1, 51):
            apply(self.db, i, i * 17)

    def test_rollback_after_drop(self):
        before = rows(self.db)
        with self.assertRaises(sqlite3.IntegrityError):
            upgrade(self.db, True)
        self.assertEqual(version(self.db), 1)
        self.assertEqual(rows(self.db), before)
        upgrade(self.db, False)
        self.assertEqual(version(self.db), 2)
        self.assertEqual(rows(self.db), before)
        self.assertEqual(apply(self.db, 51, 867), [51, 22542])

    def test_invalid_replay(self):
        for schema in (1, 2):
            if schema == 2:
                upgrade(self.db, False)
            before = rows(self.db)
            for i, n in ((50, 850), (50, 1), (52, 884), (51, -1)):
                with self.assertRaises(ValueError):
                    apply(self.db, i, n)
            self.assertEqual(rows(self.db), before)


def read(name="regrow"):
    with gzip.open(
        Path(__file__).resolve().parents[1]
        / f"evidence/2027-01-01-regrow/{name}.json.gz"
    ) as f:
        return json.load(f)


class Evidence(unittest.TestCase):
    def test_live_record(self):
        r = read()
        self.assertIs(r["passed"], True)
        self.assertEqual(audit(r), r["max_ms"])

    def test_superseded_check(self):
        failed = read("failed")
        self.assertIs(failed["passed"], False)
        self.assertEqual(failed["rounds"][1]["checkpoint"][2], 2)
        audit(failed)

    def test_tampering(self):
        for fault in (
            "duplicate",
            "schema",
            "rollback",
            "nonce",
            "cpu",
            "ledger",
            "answer",
            "missing",
        ):
            r = read()
            if fault == "duplicate":
                r["dead"][1] = r["dead"][0]
            if fault == "schema":
                r["final"][1][2] = 1
            if fault == "rollback":
                r["rounds"][1]["checkpoint"][3] -= 1
            if fault == "nonce":
                r["rounds"][0]["pair"][1][1] = "wrong"
            if fault == "cpu":
                r["resize"].pop()
            if fault == "ledger":
                r["ledger"][82][1] += 2
            if fault == "answer":
                r["answers"][49][1] += 1
            if fault == "missing":
                r["points"].pop()
            with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                audit(r)
