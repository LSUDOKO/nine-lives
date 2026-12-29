"""Replay failure controls and guest continuity checks from the hosted port trial."""
import json
from pathlib import Path
import unittest

DATA = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-port26"


def load(name):
    return json.loads((DATA / (name + ".json")).read_text())


class PortTrace(unittest.TestCase):
    def test_expected_losses_really_stopped(self):
        for name in ("kills-nine-both", "kills-stock-monitor"):
            with self.subTest(name=name):
                r = load(name)
                self.assertEqual(r["phase"], "stopped")
                self.assertTrue(r["broken"])
                self.assertEqual(len(r["kills"]), 1)
                self.assertIs(r["kills"][0]["survived"], False)
                self.assertEqual(r["summary"]["survived"], 0)

    def test_injection_matrix(self):
        for case in ("monitor", "mixed", "young", "crash", "storage", "monitor-big"):
            with self.subTest(case=case):
                r = load("kills-nine-" + case)
                count = 60 if case == "storage" else 100
                self.assertEqual(r["target"], case.removesuffix("-big"))
                self.assertEqual(len(r["kills"]), count)
                self.assertEqual(r["summary"]["survived"], count)
                self.assertTrue(all(row["survived"] for row in r["kills"]))
                self.assertTrue(r["checks"] and all(r["checks"].values()))
                self.assertFalse(r["broken"])
                self.assertFalse(r["disk"]["wrong"] or r["disk"]["errors"])
                self.assertGreater(r["disk"]["reads"], 0)
                if case == "storage":
                    for row in r["kills"]:
                        self.assertGreater(min(row["storage_pid"], row["replacement_pid"]), 1)
                        self.assertNotEqual(row["storage_pid"], row["replacement_pid"])
                if case == "monitor-big":
                    self.assertEqual((r["cpus"], r["memory"], r["filled_mib"]), (4, "4G", 1536))

    def test_other_guest_checks(self):
        for trial in ("stream", "points", "upgrade", "renewal"):
            with self.subTest(trial=trial):
                r = load(trial)
                self.assertTrue(r["checks"] and all(r["checks"].values()))
                if trial in ("upgrade", "renewal"):
                    self.assertEqual(len(r["ready_ns"]), 6)
                    self.assertLessEqual(max(r["ready_ns"].values()), 10_000_000_000)
        points = load("points")["points"]
        self.assertEqual(len(points), 26)
        self.assertTrue(all(v["deaths"] > 0 for v in points.values()))
        before = load("before/shapes")["steps"]
        self.assertEqual([i for i, stage in enumerate(before) if not stage["ok"]], [13, 14])
        replay = load("before/reproduced")["steps"]
        self.assertEqual([i for i, stage in enumerate(replay) if not stage["ok"]], [13, 14])
        steps = load("shapes")["steps"]
        self.assertEqual(len(steps), 15)
        self.assertEqual([s["step"] for s in steps], [s["step"] for s in before])
        self.assertTrue(steps and all(step["ok"] for step in steps))
        for variant in ("stock", "nine"):
            self.assertFalse(load("shrink-" + variant)["silent"])
        ledger = load("transactions")
        self.assertTrue(ledger["passed"])
        self.assertEqual(sum(ledger["result"]["balances"]), 10000)
        self.assertEqual(len(ledger["result"]["receipts"]), 5)
