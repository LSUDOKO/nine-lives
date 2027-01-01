import unittest

from experiments import check_continuity as records
from experiments.streams import audit


class Records(unittest.TestCase):
    def test_records(self):
        self.assertEqual(len(records.audit()), 12)

    def test_detect_lost_continuity(self):
        r = records.read("replay.json")
        r["prefixes"].pop()
        with self.assertRaises(RuntimeError):
            records.point(r)
        r = records.read("offsite.json")
        r["target_boot"] = r["boot"]
        with self.assertRaises(RuntimeError):
            records.offsite(r)
        r = records.read("streams.json")
        r["responses"][-1][0] = "new connection"
        with self.assertRaises(RuntimeError):
            audit(r)
        r = records.read("rescue.json")
        r["after"] = "reboot"
        with self.assertRaises(RuntimeError):
            records.rescue(r)

    def test_policy_tampering(self):
        import gzip
        import json

        from benchmarks.roundtrip import verify

        report = json.loads(
            gzip.decompress((records.BASE / "feedback-1.json.gz").read_bytes())
        )
        row = next(sample for sample in report["rows"] if sample["mode"] == "adaptive")
        row["lead"] = 0
        with self.assertRaisesRegex(ValueError, "adaptive choice"):
            verify(report)
