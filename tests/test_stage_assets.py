import hashlib
import mmap
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from prove import stage_assets as assets


class Assets(unittest.TestCase):
    def test_live_mapping_is_staged_once_and_never_replaced(self):
        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder), Path(folder) / "seen"
            data = b"asset" * 300000
            src = old / (hashlib.sha256(data).hexdigest() + ".assets")
            src.write_bytes(data)
            target = new / src.name
            with patch.object(assets, "OLD", old), patch.object(assets, "NEW", new), \
                    src.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ):
                self.assertEqual(assets.prepare([os.getpid()] * 2)["copied"], 1)
                self.assertEqual(target.read_bytes(), data)
                self.assertEqual(target.stat().st_mode & 0o777, 0o444)
                self.assertEqual(assets.prepare([os.getpid()])["copied"], 0)
                target.unlink()
                target.write_bytes(b"collision")
                with self.assertRaises(ValueError):
                    assets.stage(src, new)
                self.assertEqual(target.read_bytes(), b"collision")

    def test_wrong_bytes_and_symlinks_leave_no_image(self):
        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder), Path(folder) / "seen"
            src = old / ("0" * 64 + ".assets")
            src.write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                assets.stage(src, new)
            src.unlink()
            src.symlink_to(__file__)
            with self.assertRaises(OSError):
                assets.stage(src, new)
            self.assertFalse(list(new.iterdir()))
