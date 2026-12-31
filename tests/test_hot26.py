"""Exercise the opt-in page selection without exposing any host mappings."""
import io
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from benchmarks.hot26 import publish_pages
from benchmarks.roundtrip import plan, verify


class GuestHint(unittest.TestCase):
    def test_bitmap_rejects_hidden_duplicate_and_nonresident_frames(self):
        class GuestMap(io.BytesIO):
            def seek(self, offset):
                # Substitute the beginning of our guest-only fixture.
                return super().seek(0)

        present = 1 << 63
        pages = bytearray(32768 * 4096)
        good = b"".join(struct.pack("=Q", present | i) for i in range(32768))
        with patch("builtins.open", return_value=GuestMap(good)), patch.object(Path, "write_text") as write:
            publish_pages(pages)
            image = bytes.fromhex(write.call_args.args[0])
            self.assertEqual(image, bytes([1]) * 32768 + bytes(32768))
        for bad in (0, present | 1, present | 65536):
            with self.subTest(entry=bad), \
                    patch("builtins.open", return_value=GuestMap(struct.pack("=Q", bad) + good[8:])), \
                    patch.object(Path, "write_text") as write, self.assertRaises(RuntimeError):
                publish_pages(pages)
            write.assert_not_called()

    def test_replay_requires_complete_hinted_mapping(self):
        data = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-load/roundtrip.json"
        report = json.loads(data.read_text())
        report["hints"] = True
        for row, (action, mode) in zip(report["rows"], plan(True, True)):
            self.assertEqual(action, row["action"])
            row["mode"] = mode
            row["prefault_bytes"] = (128 if mode == "hinted" else 256) << 20
        verify(report)
        row = next(r for r in report["rows"] if r["mode"] == "hinted")
        row["prefault_bytes"] -= 4096
        with self.assertRaisesRegex(ValueError, "incomplete hinted mapping"):
            verify(report)
