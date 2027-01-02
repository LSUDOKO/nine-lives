"""Replay the ten trials with damaged packets: every transcript, receipt and count of refused segments."""

import json
import unittest
from pathlib import Path

from experiments.pg_chain.verify import verify_loaded

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-02-damaged-links"


class DamagedLinks(unittest.TestCase):
    def test_ten_trials(self):
        hosts, rows, refused, held = set(), 0, 0, 0
        for path in ROOT.glob("trial-*/chain.json"):
            r = json.loads(path.read_text())
            verify_loaded(r, path.with_name("receipts.tsv.gz"), "namespaces")
            self.assertEqual(r["profile"], "corrupt")
            last = {}  # The kernel counts from the start, so each server's last count is its whole.
            for turn in r["turns"]:
                last.update(turn["refused"])
            self.assertEqual(len(last), 4)
            self.assertTrue(all(last.values()))
            refused += sum(last.values())
            hosts.add(r["host_boot"])
            rows += r["total"]
            held += sum(payment[1] > 0 for payment in r["payments"])
        self.assertEqual((len(hosts), rows, held, refused), (10, 274196, 480, 11621))
