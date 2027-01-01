"""Cross-check the two hosted runs without a KVM host."""
import json
from pathlib import Path
import statistics
import unittest

from benchmarks.roundtrip import verify

DATA = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-client"


class RecordedClient(unittest.TestCase):
    def test_request_windows(self):
        report = json.loads((DATA / "roundtrip.json").read_text())
        groups = verify(report)
        self.assertEqual(sum(len(r["samples"]) for r in report["rows"]), 5951)
        for group, pause, peak, worst, slow in [
            ("kill/demand", 15.72, 221.26, 229.12, 10),
            ("kill/on", 64.58, 96.55, 100.81, 2),
            ("kill/overlap", 15.67, 88.79, 94.42, 0),
            ("renew/demand", 15.81, 227.57, 271.94, 10),
            ("renew/on", 64.31, 95.93, 106.78, 3),
            ("renew/overlap", 16.61, 89.37, 130.62, 2),
        ]:
            with self.subTest(group=group):
                pauses = [r["pause_us"] for r in report["rows"]
                          if r["action"] + "/" + r["mode"] == group]
                self.assertEqual(len(pauses), 10)
                self.assertAlmostEqual(statistics.median(pauses) / 1000, pause, delta=.00501)
                self.assertAlmostEqual(groups[group]["median_peak_ms"], peak, places=2)
                self.assertAlmostEqual(groups[group]["worst_ms"], worst, places=2)
                self.assertEqual(groups[group]["windows_over_100_ms"], slow)

    def test_storage_restart_chain(self):
        report = json.loads((DATA / "kills.json").read_text())
        progress = (DATA / "kills.jsonl").read_text().splitlines()
        self.assertEqual(len(progress), 60)
        self.assertEqual(len(report["kills"]), 60)
        self.assertEqual(report["disk"], dict(writes=25417, reads=25417, wrong=0, errors=[]))
        self.assertEqual(len(report["checks"]), 10)
        self.assertTrue(all(report["checks"].values()))
        previous = None
        for life, (line, row) in enumerate(zip(progress, report["kills"]), 2):
            self.assertEqual(json.loads(line), {k: v for k, v in row.items()
                                                if k not in ("disk_ms", "waited_ms")})
            self.assertEqual(row["life"], life)
            self.assertTrue(row["survived"])
            self.assertEqual(row["failed"], 0)
            self.assertEqual(row["target"], "storage")
            self.assertGreater(min(row["storage_pid"], row["replacement_pid"]), 1)
            self.assertNotEqual(row["storage_pid"], row["replacement_pid"])
            if previous is not None:
                self.assertEqual(row["storage_pid"], previous)
            previous = row["replacement_pid"]
