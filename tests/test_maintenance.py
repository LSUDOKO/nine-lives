"""The maintenance gate needs proof of a new commit from a healthy writer."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from prove.guest.receipt_ready import progress


class Maintenance(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "receipts.db"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE receipts(id INTEGER PRIMARY KEY, writer TEXT, cents INTEGER)")
        self.db.execute("INSERT INTO receipts VALUES (1, 'same', 7)")
        self.db.commit()

    def test_stalled_or_uncommitted_writer(self):
        self.db.execute("INSERT INTO receipts VALUES (2, 'same', 14)")
        self.assertFalse(progress(self.path, timeout=0.05))

    def test_committed_progress(self):
        for writer, amount, expected in [("same", 14, True), ("restart", 14, False), ("same", 13, False)]:
            self.db.execute("DELETE FROM receipts WHERE id=2")
            self.db.commit()

            def commit(_):
                self.db.execute("INSERT INTO receipts VALUES (2, ?, ?)", (writer, amount))
                self.db.commit()

            with self.subTest(writer=writer, cents=amount), patch("time.sleep", commit):
                self.assertEqual(progress(self.path), expected)
