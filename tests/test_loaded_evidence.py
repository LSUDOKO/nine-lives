"""Reconcile the hosted receipts on every offline check."""

import json
import unittest
from pathlib import Path

from experiments.pg_chain.verify import verify_loaded

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-02-pg-loaded"


class Evidence(unittest.TestCase):
    def test_traffic(self):
        boots = set()
        for run in (ROOT, ROOT / "repeat"):
            record = json.loads((run / "chain.json").read_text())
            archive = run / "receipts.tsv.gz"
            verify_loaded(record, archive, "namespaces")
            boots.add(record["boot"])
            with self.assertRaises(RuntimeError):
                verify_loaded(record, archive, "ec2")
        self.assertEqual(len(boots), 2)

    def test_stock(self):
        report = json.loads((ROOT / "unprotected.json").read_text())
        self.assertIs(report["removed"], True)
        self.assertEqual(report["before"], report["after"])
        for kind in ("start", "ack", "open"):
            self.assertEqual(
                sorted(
                    int(row.split("|")[1])
                    for row in report["before"]
                    if row.startswith(kind + "|")
                ),
                list(range(1, 17)),
            )
        self.assertEqual(report["no_progress_seconds"], 15)
        sample = report["load"]
        self.assertGreaterEqual(sample["sample_s"], 5)
        self.assertEqual(report["last"], report["drained"])
        self.assertEqual(len(report["last"]), 16)
        for before, armed, last in zip(
            sample["before"], sample["armed"], report["last"], strict=True
        ):
            self.assertLess(before, armed)
            self.assertLessEqual(armed, last)
