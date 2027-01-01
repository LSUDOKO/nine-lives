import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.overlap import order, verify
from benchmarks.prefault import policy


class Overlap(unittest.TestCase):
    def test_selector_requires_support_and_excludes_sync_mode(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / "test.lives"
            state = dict(machine="vm", life=1, prefault_bytes=0)
            path.write_text(json.dumps(state))
            with self.assertRaisesRegex(ValueError, "lacks"):
                policy(root, "vm", "overlap")
            path.write_text(json.dumps(dict(state, overlap_supported=True)))
            self.assertEqual(policy(root, "vm", "overlap")["policies"], ["overlap"])
            with self.assertRaisesRegex(ValueError, "before switching"):
                policy(root, "vm", "on")
            self.assertFalse(policy(root, "vm", "off")["requested"])
            self.assertEqual(policy(root, "vm", "on")["policies"], ["on"])

    def test_a_shorter_pause_can_lose_on_total_cost(self):
        rows = [dict(mode=mode, seq=i, life=i, boot="one", pages=32768, renewed=True,
                     first_ns=100, second_ns=50, standstill_us=1 if mode == "overlap" else 3,
                     total_ns=8000 if mode == "overlap" else 7000,
                     prefault_bytes=0 if mode == "demand" else 4096)
                for i, mode in enumerate(order(49), 2)]
        run = dict(seed=49, action="renew", rows=rows, boot="one")
        summary = verify(run)
        self.assertEqual(summary["standstill_us"]["overlap_wins"], 20)
        self.assertEqual(summary["total_ns"]["overlap_wins"], 0)
        for k, v in dict(life=0, renewed=False, mode="bad", boot="two", standstill_us=0,
                         prefault_bytes=1).items():
            with self.subTest(key=k), self.assertRaises(ValueError):
                verify(dict(run, rows=[dict(rows[0], **{k: v}), *rows[1:]]))
        with self.assertRaises(ValueError):
            verify(dict(run, rows=rows[:-1]))
