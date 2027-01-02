import json
import unittest
from pathlib import Path

from prove.replay import budget, sweeps, transfers

RUN = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-transfers"


class Replay(unittest.TestCase):
    def test_pause_is_not_client_wait(self):
        rows = [dict(target="keeper")]
        for pause, wait in [(10, 10), (10, 11), (11, 10), (11, 11)]:
            rows.append(dict(target="monitor", standstill_ms=pause, waited_ms=wait))
        self.assertEqual(budget(rows, 10), (4, 2, 2, 1))
        for limit in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                budget(rows, limit)

    def test_reject_each_corrupt_transfer_even_with_pass_flag(self):
        original = (RUN / "transactions.json").read_text()
        self.assertEqual(transfers(json.loads(original), legacy=True), 323)
        for i in range(6):
            report = json.loads(original)
            report["events"][i]["life"] += 1
            with self.assertRaises(ValueError):
                transfers(report, legacy=True)
        for key in ("receipts", "balances"):
            report = json.loads(original)
            report["result"][key].reverse()
            with self.assertRaises(ValueError):
                transfers(report, legacy=True)

    def test_reject_single_bad_life_anywhere_in_either_run(self):
        for name in ("first-touch", "first-touch-repeat"):
            report = json.loads((RUN / (name + ".json")).read_text())
            sweeps(report)
            for i, row in enumerate(report["rows"]):
                row["life"] += 1
                with self.subTest(name=name, row=i), self.assertRaises(ValueError):
                    sweeps(report)
                row["life"] -= 1
            report["summary"]["median_paired_first_delta_ms"] = 0
            with self.assertRaises(ValueError):
                sweeps(report)
