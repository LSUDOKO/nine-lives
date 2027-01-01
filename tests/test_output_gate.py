import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from experiments.gate import Gate


class Output(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "ledger.sqlite"
        self.gate = Gate(self.file)
        self.addCleanup(lambda: self.gate.close())

    def test_exclusive(self):
        with self.assertRaises(BlockingIOError):
            Gate(self.file)

    def test_partition_and_reopen(self):
        calls = []

        def apply(epoch, n, data):
            calls.append((epoch, n, data))
            return b"saved"

        primary = Mock(side_effect=[b"saved", TimeoutError(), b"late"])
        for n in [1, 2]:
            self.assertEqual(self.gate.submit(bytes([n]), primary, apply), b"saved")
        self.gate.close()
        self.gate = Gate(self.file)
        self.assertEqual(self.gate.submit(b"three", primary, apply), b"saved")
        self.assertEqual(primary.call_count, 2)
        self.assertEqual(calls, [(1, 1, b"\1"), (1, 2, b"\2"), (2, 3, b"three")])

    def test_no_replica_no_publication(self):
        primary = Mock()
        with self.assertRaises(TimeoutError):
            self.gate.submit(b"order", primary, Mock(side_effect=TimeoutError))
        primary.assert_not_called()
        with self.assertRaisesRegex(RuntimeError, "unresolved"):
            self.gate.next_frame()

    def test_disagreement_persists(self):
        with self.assertRaisesRegex(RuntimeError, "disagreement"):
            self.gate.submit(
                b"order", Mock(return_value=b"yes"), Mock(return_value=b"no")
            )
        self.gate.close()
        self.gate = Gate(self.file)
        with self.assertRaisesRegex(RuntimeError, "unresolved"):
            self.gate.submit(b"repeat", None, None)
