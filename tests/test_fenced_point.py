import unittest
from unittest.mock import patch

from experiments.fenced_point import Journal, restore


class Fencing(unittest.TestCase):
    def setUp(self):
        self.j = Journal(":memory:")
        self.addCleanup(self.j.db.close)
        self.j.append(1, 1, 17)
        self.j.transition("active", 1)

    def test_epochs(self):
        for phase in ("frozen", "creating", "validating"):
            with self.assertRaises(RuntimeError):
                self.j.append(2, 2, 34)
            self.j.transition(phase, 2)
            with self.assertRaises(RuntimeError):
                self.j.transition(phase, 2)
        for epoch, key in [(1, 2), (2, 1), (2, 3)]:
            with self.assertRaises(RuntimeError):
                self.j.append(epoch, key, 34)
        self.j.append(2, 2, 34)
        self.assertEqual(self.j.history(), [[1, 17], [2, 34]])

    @patch("experiments.fenced_point.made")
    @patch("experiments.fenced_point.info")
    def test_lost_response(self, info, made):
        info.side_effect = [
            TimeoutError(),
            {"phase": "running"},
            {"phase": "stopped"},
            {"phase": "stopped"},
        ]
        made.side_effect = TimeoutError()
        for error in [TimeoutError, RuntimeError, TimeoutError, RuntimeError]:
            with self.assertRaises(error):
                restore(self.j, "vm", "disk", "point", "other", "net")
        made.assert_called_once()
