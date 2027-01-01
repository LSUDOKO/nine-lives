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
                    def wait_for_rows(minimum):
                        # A WAL file can exist before the schema or first row commits.
                        until = time.monotonic() + 10
                        path = Path(folder) / "receipts.db"
                        while time.monotonic() < until:
                            self.assertIsNone(writer.poll())
                            if path.exists():
                                reader = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
                                try:
                                    if (reader.execute("SELECT 1 FROM sqlite_master WHERE name='receipts'").fetchone()
                                            and reader.execute("SELECT count(*) FROM receipts").fetchone()[0] >= minimum):
                                        return
                                finally:
                                    reader.close()
                            time.sleep(0.02)
                        self.fail(f"writer did not commit {minimum} receipts")
                    wait_for_rows(3)
                    first = snapshot()
                    wait_for_rows(int(first[2]) + 1)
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
