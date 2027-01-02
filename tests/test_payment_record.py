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

    def test_missing_or_duplicated_retries_cannot_pass_as_legacy(self):
        path = Path(__file__).resolve().parents[1] / "evidence/2027-01-01-retry/transactions.json"
        for change in ("strip", "repeat", "truncate"):
            report = json.loads(path.read_text())
            events = report["retry_events"]
            rows = report["result"]["retries"]
            if change == "strip":
                del report["retry_events"], report["result"]["retries"]
            elif change == "repeat":
                events[-1], rows[-1] = events[0], rows[0]
            else:
                events.pop()
                rows.pop()
            with self.subTest(change=change), self.assertRaises(ValueError):
                transfers(report)
