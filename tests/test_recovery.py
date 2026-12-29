import random
import unittest

from benchmarks.recovery import summary, verify


class Recovery(unittest.TestCase):
    def setUp(self):
        rng = random.Random(47)
        rows = []
        warm = dict(seq=1, boot="guest", pages=32768)
        for _ in range(20):
            for mode in rng.sample(["demand", "prefault"], 2):
                n = len(rows) + 2
                warm_bytes = 4096 if mode == "prefault" else 0
                rows.append(dict(warm, life=n, seq=n, mode=mode, prefault_bytes=warm_bytes,
                                 first_ns=100 if warm_bytes else 400, second_ns=100,
                                 standstill_us=2000 if warm_bytes else 1000,
                                 total_ns=3000000 if warm_bytes else 2000000))
        self.report = dict(seed=47, rows=rows, warmup=warm, summary=summary(rows))

    def test_faster_sweep_can_still_lose(self):
        result = verify(self.report)
        self.assertEqual(result["median_saved_ms"], -1)
        self.assertEqual(result["faster_pairs"], 0)

    def test_archived_runs(self):
        import json
        from pathlib import Path
        folder = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-prefault"
        for path in (folder / "azure.json", folder / "aws.json"):
            report = json.loads(path.read_text())
            self.assertEqual(verify(report)["faster_pairs"], 20)
            for row in report["rows"]:
                self.assertEqual(row["prefault_bytes"], 256 << 20 if row["mode"] == "prefault" else 0)

    def test_bad_trace(self):
        rows = self.report["rows"]
        for key, value in dict(boot="new", seq=1, life=1, pages=1, first_ns=-1, mode="wrong",
                               total_ns=0, prefault_bytes=1).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(dict(self.report, rows=[dict(rows[0], **{key: value}), *rows[1:]]))
        with self.assertRaises(ValueError):
            verify(dict(self.report, rows=rows[:-1]))
        with self.assertRaises(ValueError):
            verify(dict(self.report, summary={}))
        for row in rows:
            row["prefault_bytes"] = 0
        with self.assertRaisesRegex(ValueError, "prefault"):
            verify(self.report)


class Policy(unittest.TestCase):
    def test_explicit_machine_and_exclusive_marker(self):
        import json
        import tempfile
        from pathlib import Path
        from benchmarks.prefault import policy

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "vmm.mch_demo.lives"
            state = dict(machine="mch_demo", life=1)
            path.write_text(json.dumps(state))
            with self.assertRaisesRegex(ValueError, "lacks"):
                policy(root, "mch_demo", "on")
            path.write_text(json.dumps(dict(state, prefault_bytes=0)))
            with self.assertRaisesRegex(ValueError, "exact"):
                policy(root, "demo", "on")
            for action in ("on", "on", "status"):
                self.assertTrue(policy(root, "mch_demo", action)["requested"])
            self.assertFalse(policy(root, "mch_demo", "off")["requested"])
            marker = path.with_suffix(".prefault")
            marker.touch()
            with self.assertRaisesRegex(ValueError, "another"):
                policy(root, "mch_demo", "off")
            self.assertTrue(marker.exists())
