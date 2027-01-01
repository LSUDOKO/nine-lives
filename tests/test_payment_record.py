import json
import unittest
from pathlib import Path

from prove.replay import transfers


class PaymentRecord(unittest.TestCase):
    def test_recorded_retry(self):
        path = Path(__file__).resolve().parents[1] / "evidence/2027-01-01-retry/transactions.json"
        report = json.loads(path.read_text())
        self.assertEqual(len(report["retry_events"]), 4)
        self.assertEqual(transfers(report), 901)
