import struct
import unittest
from benchmarks.roundtrip import check_order, plan, reverse_frames


class Traversal(unittest.TestCase):
    def test_reverse_preserves_guest_frames(self):
        bitmap = bytes([0, 1]) * 32768
        frames = struct.pack("<32768H", *range(1, 65536, 2))
        backward = reverse_frames(frames)
        check_order(backward, bitmap)
        self.assertEqual(struct.unpack_from("<HH", backward), (65535, 65533))
        self.assertEqual(reverse_frames(backward), frames)
        with self.assertRaises(struct.error):
            reverse_frames(frames[2:])

    def test_all_three_policies_see_both_events(self):
        cases = plan(True, "traversal")
        for action in ("renew", "kill"):
            for mode in ("duo", "forward", "reverse"):
                self.assertEqual(cases.count((action, mode)), 10)
