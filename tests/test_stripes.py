import base64
from pathlib import Path
import subprocess
import tempfile
import unittest

from benchmarks.stripes import checker
from benchmarks.roundtrip import plan


class Stripes(unittest.TestCase):
    def test_partitions_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            so = Path(tmp) / "scan.so"
            source = Path(__file__).resolve().parents[1] / "benchmarks/scan.c"
            subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-nostdlib",
                            source, "-o", so], check=True)
            binary = base64.b64encode(so.read_bytes())
        expected = bytes(range(13))
        area = bytearray(len(expected) * 4096)
        area[::4096] = expected
        check = checker(area, expected, binary)
        for n in (2, 4):
            self.assertTrue(check(n))
            for i in range(0, len(area), 4096):
                area[i] ^= 1
                self.assertFalse(check(n))
                area[i] ^= 1
        with self.assertRaises(ValueError):
            check(0)
        with self.assertRaises(ValueError):
            checker(area[:-1], expected, binary)

    def test_balanced_design(self):
        cases = plan(True, "stripes")
        self.assertEqual(len(cases), 60)
        for action in ("kill", "renew"):
            for mode in ("nodelay", "split2", "split4"):
                self.assertEqual(cases.count((action, mode)), 10)
