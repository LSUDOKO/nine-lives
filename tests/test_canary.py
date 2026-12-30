"""A delayed canary failure must halt a partially completed rollout."""
import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from test_ninelives import tool


class Canary(unittest.TestCase):
    def setUp(self):
        self.rows = {name: dict(machine=name, monitor=os.getpid(), life=2, alive=True,
                                kept=True, keeper=3, outdated=False)
                     for name in ("mch_c", "mch_a", "mch_b")}
        self.sent = []
        self.probes = 0

    def handoff(self, one, sig):
        self.sent.append(one["machine"])
        new = dict(one, life=3)
        self.rows[one["machine"]] = new
        return new, dict(standstill_us=1, renewed=True, failed=0, pid=one["monitor"])

    def trial(self, fault="", at=2, token="mch_c@2", binary=sys.executable):
        def probe(one, path, stage):
            if one["machine"] == "mch_c":
                self.assertEqual(stage, "after")
                self.probes += 1
                if self.probes == at:
                    if fault == "boot":
                        return b"other"
                    if fault == "service":
                        raise tool.Refused("unhealthy")
                    if fault:
                        self.rows["mch_c"] = dict(one, **{fault: 99})
            return b"same"

        with redirect_stdout(io.StringIO()), patch.object(tool, "MONITOR", Path(binary)), \
                patch.object(tool, "machine", self.rows.__getitem__), \
                patch.object(tool, "guest_check", probe), patch.object(tool, "end", self.handoff):
            return tool.renew(["--canary", token, "--guest-check", "/ready", "mch_a", "mch_b"])

    def test_healthy(self):
        self.assertEqual(self.trial(), 0)
        self.assertEqual(self.probes, 3)
        self.assertEqual(self.sent, ["mch_a", "mch_b"])

    def test_late_failure(self):
        for fault in ("boot", "monitor", "keeper", "life", "service", "outdated"):
            with self.subTest(fault=fault):
                self.setUp()
                with self.assertRaises(tool.Refused):
                    self.trial(fault)
                self.assertEqual(self.sent, ["mch_a"])

    def test_final_check(self):
        with self.assertRaises(tool.Refused):
            self.trial("service", at=3)
        self.assertEqual(self.sent, ["mch_a", "mch_b"])

    def test_wrong_build_stale_life_and_overlap(self):
        for args in (dict(binary=__file__), dict(token="mch_c@1"), dict(token="mch_a@2"),
                     dict(token="mch_c"), dict(token="")):
            with self.assertRaises(tool.Refused):
                self.trial(**args)
        self.assertFalse(self.sent)
