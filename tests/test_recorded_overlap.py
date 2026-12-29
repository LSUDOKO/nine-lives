"""Recompute the two published KVM comparisons from the original rows."""
import json
import unittest
from pathlib import Path

from benchmarks.overlap import verify


class RecordedOverlap(unittest.TestCase):
    def test_recorded_blocks(self):
        root = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-overlap"
        for folder, wins, complete in [(root, (16, 9), (18, 20)), (root / "queue", (17, 20), (20, 20))]:
            for i, action in enumerate(("kill", "renew")):
                with self.subTest(folder=folder, action=action):
                    report = json.loads((folder / f"overlap-{action}.json").read_text())
                    self.assertEqual(report["action"], action)
                    result = verify(report)
                    self.assertEqual(result["standstill_us"]["overlap_wins"], 20)
                    self.assertEqual(result["total_ns"]["overlap_wins"], wins[i])
                    full = sum(r["prefault_bytes"] == 256 << 20
                               for r in report["rows"] if r["mode"] == "overlap")
                    self.assertEqual(full, complete[i])
