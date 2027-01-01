import unittest

from benchmarks.mirror import audit as verify
from experiments.check_failover import LIVE, READS, audit, read, witnessed


class FailoverRecords(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(len(audit()), 7)

    def test_late_primary(self):
        a = read(LIVE[0], "source")
        b = read(LIVE[0], "destination")
        b["epochs"][-1] = 1
        with self.assertRaises(RuntimeError):
            witnessed(a, b)

    def test_foreign_receipt(self):
        a = read(LIVE[0], "source")
        b = read(LIVE[0], "destination")
        b["receipts"][-1][0][2] += 1
        with self.assertRaises(RuntimeError):
            witnessed(a, b)

    def test_no_cherry_picked_winners(self):
        r = read(READS[0], "mirror-1")
        r["rows"][0]["winners"][0] ^= 1
        with self.assertRaises(RuntimeError):
            verify(r)

    def test_stalled_replica(self):
        r = read(READS[0], "mirror-1")
        r["rows"][0]["progress"][5] = r["start"][5]
        with self.assertRaises(RuntimeError):
            verify(r)
