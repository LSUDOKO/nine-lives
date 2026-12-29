"""Validate the public 29 December artifacts without a cluster."""
import json
import re
import unittest
from pathlib import Path

from benchmarks.first_touch import summarize
from prove.guest.ledger import CASES

RUN = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-transfers"


class RecordedTransfers(unittest.TestCase):
    def test_ledger(self):
        report = json.loads((RUN / "transactions.json").read_text())
        self.assertIs(report["passed"], True)
        self.assertNotEqual(report["observer"], report["server"])
        receipts = []
        self.assertEqual(len(report["events"]), 6)
        for n, (event, (action, phase)) in enumerate(zip(report["events"], CASES), 1):
            self.assertEqual((event["number"], event["action"], event["phase"]), (n, action, phase))
            self.assertEqual(event["life"], n)
            if action != "control":
                self.assertGreater(event["standstill_us"], 0)
            if phase != "rollback":
                receipts.append([n, n * 17])
        self.assertEqual(report["result"]["receipts"], receipts)
        total = sum(v for _, v in receipts)
        self.assertEqual(report["result"]["balances"], [10000 - total, total])

    def test_first_touch(self):
        for name in ("first-touch.json", "first-touch-repeat.json"):
            with self.subTest(name=name):
                self.check_sweeps(json.loads((RUN / name).read_text()))

    def check_sweeps(self, report):
        rows = report["rows"]
        self.assertEqual(len(rows), 40)
        self.assertEqual(report["pairs"], 20)
        self.assertEqual(report["warmup"]["boot"], rows[0]["boot"])
        self.assertEqual(summarize(rows), report["summary"])
        life = 1
        for row in rows:
            if row["mode"] == "kill":
                life += 1
                self.assertGreater(row["standstill_us"], 0)
            self.assertEqual(row["life"], life)

    def test_sqlite_demo(self):
        text = (RUN / "try.txt").read_text()
        rows = re.findall(r"boot (\S+)  writer (\S+)  receipts 1\.\.(\d+)  SQLite OK", text)
        self.assertEqual(len(set((boot, writer) for boot, writer, _ in rows)), 1)
        self.assertEqual([int(n) for _, _, n in rows], [165, 352, 544, 724])
        self.assertEqual(re.findall(r"in life (\d+)", text), ["2", "3", "4"])

    def test_renewal(self):
        for name in ("renew.json", "upgrade.json"):
            with self.subTest(name=name):
                self.check_batch(json.loads((RUN / name).read_text()))

    def check_batch(self, report):
        self.assertEqual(report["machines"], 6)
        self.assertEqual(len(report["standstill_ms"]), 6)
        self.assertGreaterEqual(len(report["checks"]), 7)
        for check, passed in report["checks"].items():
            self.assertIs(passed, True, check)
