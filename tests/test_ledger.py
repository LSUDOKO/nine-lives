"""Run both guest programs on loopback. Never claim a VM handoff here."""
import socket
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from prove.guest import ledger


class Ledger(unittest.TestCase):
    def test_boundaries(self):
        seen = []
        with tempfile.TemporaryDirectory() as folder, socket.create_server(("127.0.0.1", 0)) as server:
            with ThreadPoolExecutor(1) as pool:
                task = pool.submit(ledger.serve, server, Path(folder) / "ledger.db")
                result = ledger.observe(*server.getsockname(), lambda n, op, stage: seen.append((op, stage)))
                task.result()
        self.assertEqual(seen, list(ledger.CASES))
        self.assertEqual(result["balances"], [9677, 323])
        self.assertEqual(result["receipts"], [[1, 17], [3, 51], [4, 68], [5, 85], [6, 102]])

    def test_client_rejects_incorrect_credit_even_when_sqlite_is_healthy(self):
        with tempfile.TemporaryDirectory() as folder, socket.create_server(("127.0.0.1", 0)) as server:
            path = Path(folder) / "ledger.db"
            def corrupt(*args):
                db = sqlite3.connect(path)
                db.execute("UPDATE accounts SET cents=cents+1 WHERE id=2")
                db.commit()
                db.close()

            with ThreadPoolExecutor(1) as pool:
                task = pool.submit(ledger.serve, server, path)
                with self.assertRaisesRegex(RuntimeError, "wrong receipt or balance"):
                    ledger.observe(*server.getsockname(), corrupt)
                with self.assertRaises((ValueError, OSError)):
                    task.result()
