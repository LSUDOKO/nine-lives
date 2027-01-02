"""Replay the disk-backed results and reject duplicated runner identities."""

import json
import unittest
from pathlib import Path

from experiments.pg_chain.encoding import replay

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-02-encoding"


class EncodingEvidence(unittest.TestCase):
    def test_recorded_profiles(self):
        hosts = set()
        guests = set()
        for profile, expected in (("gigabit", 286828), ("unlimited", 107852)):
            root = ROOT / profile
            self.assertEqual(
                replay(root), json.loads((root / "summary.json").read_text())
            )
            total = 0
            for path in root.glob("chain-*/chain.json"):
                r = json.loads(path.read_text())
                self.assertEqual(r["profile"], profile)
                hosts.add(r["host_boot"])
                guests.add(r["boot"])
                total += r["total"]
            self.assertEqual(total, expected)
        self.assertEqual(len(hosts), 10)
        self.assertEqual(len(guests), 10)

    def test_control(self):
        r = json.loads((ROOT / "unprotected.json").read_text())
        self.assertIn("/data ext4", r["mount"])
        self.assertIs(r["removed"], True)
        self.assertEqual(len(r["before"]), 48)
        self.assertEqual(r["before"], r["after"])
        self.assertEqual(len(r["drained"]), 16)
        self.assertEqual(r["drained"], r["last"])
        self.assertEqual(r["no_progress_seconds"], 15)
