import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.prefault import policy
from benchmarks.roundtrip import plan, verify


class Loaded(unittest.TestCase):
    def test_all_three_background_counters_must_advance(self):
        source = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-client/roundtrip.json"
        report = json.loads(source.read_text())
        report.update(heavy=True, start=[1, 1, 1])
        for n, (row, (action, mode)) in enumerate(zip(report["rows"], plan(True)), 2):
            self.assertEqual(action, row["action"])
            row.update(mode=mode, progress=[n, n, n])
        self.assertEqual(len(verify(report)), 6)
        for slot in range(3):
            row = report["rows"][22]
            row["progress"][slot] -= 1
            with self.assertRaisesRegex(ValueError, "stalled workload 22"):
                verify(report)
            row["progress"][slot] += 1

    def test_worker_cap_requires_capability_and_exclusive_marker(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            state = root / "vm.lives"
            info = dict(machine="m", life=3, prefault_bytes=0, overlap_supported=True)
            state.write_text(json.dumps(info))
            with self.assertRaises(ValueError):
                policy(root, "m", "balanced")
            state.write_text(json.dumps(dict(info, balanced_supported=True)))
            self.assertEqual(policy(root, "m", "balanced")["policies"], ["balanced"])
            for mode in ("on", "overlap"):
                with self.assertRaises(ValueError):
                    policy(root, "m", mode)
            self.assertEqual(policy(root, "m", "off")["policies"], [])

    def test_replay_hosted_load(self):
        path = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-load/roundtrip.json"
        data = json.loads(path.read_text())
        self.assertIs(data["heavy"], True)
        groups = verify(data)
        rows = data["rows"]
        self.assertEqual(sum(len(r["samples"]) for r in rows), 5792)
        self.assertEqual([b-a for a, b in zip(data["start"], rows[-1]["progress"])],
                         [70729, 70940, 21380])
        for r in rows:
            if r["mode"] != "demand":
                self.assertEqual(r["prefault_bytes"], 256 << 20)
        for event, peaks in [("kill", [401.22, 185.02, 182.61]),
                             ("renew", [432.65, 249.21, 211.19])]:
            for mode, peak in zip(("demand", "overlap", "balanced"), peaks):
                group = groups[event + "/" + mode]
                self.assertAlmostEqual(group["worst_ms"], peak, places=2)
                self.assertEqual(group["windows_over_100_ms"], 10)
