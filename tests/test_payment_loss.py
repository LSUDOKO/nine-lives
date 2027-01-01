"""Run the paired-loss verifier against an explicitly synthetic process history."""
import json
from pathlib import Path
import unittest

from experiments.payment_loss import verify


class PaymentLoss(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        # Reuse real ledger decisions. The PIDs below are only a verifier fixture.
        self.record = json.loads((root / "evidence/2027-01-01-retry/transactions.json").read_text())
        self.record["mode"] = "held"
        self.events = self.record["events"] + self.record["retry_events"]
        for i, row in enumerate(self.events):
            row["monitor"] = 101 + i
            if i:
                row["previous"] = 100 + i
            if row["action"] == "kill":
                row.update(keeper=201+i, members=[100+i, 201+i], exits=2)

    def test_valid_history(self):
        verify(self.record)

    def test_ownership_and_ledger_corruption(self):
        for row in self.events:
            if row["action"] != "kill":
                continue
            for key, bad in (("exits", 1), ("members", row["members"] + [999]),
                             ("previous", 900), ("monitor", row["previous"]),
                             ("keeper", row["monitor"])):
                with self.subTest(number=row["number"], key=key):
                    original = row[key]
                    row[key] = bad
                    with self.assertRaises(RuntimeError):
                        verify(self.record)
                    row[key] = original
        self.record["result"]["retries"][-1]["balances"] = [9098, 902]
        with self.assertRaises(ValueError):
            verify(self.record)
