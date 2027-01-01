import unittest

from benchmarks.roundtrip import check_stage, check_order, plan


class Stage(unittest.TestCase):
    def test_matched_workloads(self):
        cases = plan(True, "stage")
        self.assertEqual(len(cases), 60)
        for action in ["kill", "renew"]:
            for mode in ["hinted", "stage2", "stage4"]:
                self.assertEqual(cases.count((action, mode)), 10)

    def test_account_for_every_page_including_fallback(self):
        total = 128 << 20
        def check(mode, good, failed):
            check_stage(dict(mode=mode, host_populated=good, host_failed=failed))
        check("hinted", 0, 0)
        check("stage2", total-4096, 4096)
        check("stage4", total, 0)
        for mode, good, failed in [("hinted", total, 0), ("stage2", 0, 0),
                                    ("stage4", total-1, 1), ("stage2", -4096, total+4096)]:
            with self.assertRaises(ValueError):
                check(mode, good, failed)

    def test_order_must_cover_exactly_the_same_pages(self):
        import struct
        bitmap = bytes([1, 0]) * 32768
        order = struct.pack("<32768H", *reversed(range(0, 65536, 2)))
        check_order(order, bitmap)
        for wrong in (order[2:], bytes(len(order)), b"\x01\x00" + order[2:]):
            with self.assertRaises(ValueError):
                check_order(wrong, bitmap)
        cases = plan(True, "order")
        self.assertEqual(len(cases), 60)
        for mode in ("stage2", "ordered", "duo"):
            self.assertEqual(cases.count(("renew", mode)), 10)
            self.assertEqual(cases.count(("kill", mode)), 10)
