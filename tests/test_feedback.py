import struct
import unittest
from unittest.mock import patch
from benchmarks.roundtrip import lead_pages, rotated, check_order


class FeedbackTest(unittest.TestCase):
    def test_preserve_pages(self):
        order = struct.pack("<32768H", *range(32768))
        for lead in [0,1024,4096]:
            result = rotated(order, lead)
            self.assertEqual(int.from_bytes(result[:2], "little"), lead)
            check_order(result, bytes([1])*32768 + bytes(32768))

    @patch("benchmarks.roundtrip.scheduled", lambda row: ([row["cost"]],0,0))
    def test_learn_separately_and_fall_back(self):
        rows=[]
        for expected,cost in [(1024,8),(1024,30),(4096,20),(4096,17)]:
            self.assertEqual(lead_pages(rows,"kill"),expected)
            rows.append(dict(mode="adaptive",action="kill",lead=expected,cost=cost))
        self.assertEqual(lead_pages(rows,"kill"),4096)
        self.assertEqual(lead_pages(rows,"renew"),1024)
        rows.append(dict(mode="forward",action="kill",cost=10))
        self.assertEqual(lead_pages(rows,"kill"),0)
