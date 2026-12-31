import json
from pathlib import Path
import unittest

from benchmarks.tail_budget import check


class TailBudget(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-load/roundtrip.json"
        self.report = json.loads(path.read_text())

    def test_inclusive_miss_and_exact_sequence(self):
        self.assertTrue(check(self.report, "balanced", 212)["passed"])
        row = next(r for r in self.report["rows"] if r["mode"] == "balanced" and r["action"] == "renew")
        # Add one slow reply to the end of this window.
        row["samples"].append([row["end_ns"], 212_000_000])
        row["end_ns"] += 212_000_000
        for later in self.report["rows"][row["index"]:]:
            later["last"] += 1
        result = check(self.report, "balanced", 212)
        self.assertFalse(result["passed"])
        self.assertEqual(result["actions"]["renew"]["worst"]["sequence"], row["last"])
        self.assertEqual(result["actions"]["kill"]["misses"], 0)

    def test_missing_data_cannot_pass(self):
        with self.assertRaises(ValueError):
            check(self.report, "hinted")
        self.report["rows"].pop()
        with self.assertRaises(ValueError):
            check(self.report, "balanced", 1000)

    def test_stall_in_control_invalidates_run(self):
        self.report["rows"][0]["progress"] = self.report["start"]
        with self.assertRaisesRegex(ValueError, "stalled"):
            check(self.report, "balanced", 1000)
