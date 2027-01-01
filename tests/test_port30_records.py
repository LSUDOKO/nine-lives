"""Audit the archived proofs offline and ensure corruptions are rejected."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
import unittest


class PortRecords(unittest.TestCase):
    folder = Path(__file__).resolve().parents[1] / "evidence/2027-01-01-port30"

    def test_full_replay(self):
        with redirect_stdout(StringIO()):
            runpy.run_path(str(self.folder / "replay.py"), run_name="__main__")

    def test_corruptions(self):
        script = runpy.run_path(str(self.folder / "replay.py"))
        report = script["read"](self.folder / "large", "loaded-drop-keeper")
        verify = script["verify"]
        for field, bad in (("life", 1), ("target", "monitor"), ("survived", False),
                           ("standstill_ms", 0), ("waited_ms", 0)):
            event = report["kills"][0]
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    verify(dict(report, kills=[{**event, field: bad}, *report["kills"][1:]]),
                           "drop-keeper", 50)
        with self.assertRaises(ValueError):
            verify(dict(report, disk=dict(report["disk"], wrong=1)), "drop-keeper", 50)
