import unittest

from benchmarks.first_touch import summarize
from benchmarks.pages import sweep


class Pages(unittest.TestCase):
    def test_corrupt_page(self):
        region = bytearray(8192)
        self.assertGreater(sweep(region, bytes(2)), 0)
        region[4096] = 1
        with self.assertRaises(RuntimeError):
            sweep(region, bytes(2))

    def test_paired_delta_and_order(self):
        def row(seq, mode, ms):
            return dict(seq=seq, mode=mode, boot="one", pages=32768, first_ns=ms*1000000, second_ns=900)
        rows = [row(2, "control", 3), row(3, "kill", 2), row(4, "kill", 8), row(5, "control", 5)]
        self.assertEqual(summarize(rows)["median_paired_first_delta_ms"], 1)
        with self.assertRaises(ValueError):
            summarize(rows[:-1])
        rows[-1]["boot"] = "two"
        with self.assertRaises(ValueError):
            summarize(rows)
