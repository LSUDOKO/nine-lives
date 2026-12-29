"""Exercise the guest code locally and verify that damaged evidence fails."""
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

PROVE = Path(__file__).resolve().parents[1] / "prove"


class Demo(unittest.TestCase):
    def test_receipts(self):
        with tempfile.TemporaryDirectory() as folder:
            def guest(mode):
                return [sys.executable, "-c", (PROVE / "receipts.py").read_text(), mode, folder]

            def snapshot():
                return subprocess.check_output(guest("inspect"), text=True).split()

            with subprocess.Popen(guest("write")) as writer:
                try:
                    until = time.monotonic() + 5
                    while not (Path(folder) / "receipts.db-wal").exists():
                        self.assertLess(time.monotonic(), until)
                        time.sleep(0.02)
                    time.sleep(0.1)
                    first = snapshot()
                    time.sleep(0.1)
                    last = snapshot()
                    self.assertEqual(first[:2], last[:2])
                    self.assertGreater(int(last[2]), int(first[2]))
                finally:
                    writer.terminate()
            db = sqlite3.connect(Path(folder) / "receipts.db")
            db.execute("DELETE FROM receipts WHERE id=2")
            db.commit()
            db.close()
            result = subprocess.run(guest("inspect"), capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("missing", result.stderr)

    def test_evidence_rejects_damage_even_if_checks_are_green(self):
        offline = runpy.run_path(str(PROVE / "offline"))
        for edit in (lambda d: d["kills"].pop(),
                     lambda d: d["kills"][10].update(survived=False),
                     lambda d: d["kills"][10].update(standstill_ms=999),
                     lambda d: d["disk"].update(wrong=1)):
            run = offline["read"]("nine-monitor")
            edit(run)
            with self.assertRaises(ValueError):
                offline["verify"](run, "monitor")
