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

    def test_prefix(self):
        from experiments.fenced_point import checked_prefix

        rows = [[i, 17 * i] for i in range(1, 8)]
        for end in range(3, 7):
            self.assertEqual(checked_prefix(rows[:6], rows[:end], "validating"), end)
        for observed in [rows[:2], rows, rows[:3] + [[4, 19]], rows[1:]]:
            with self.assertRaises(RuntimeError):
                checked_prefix(rows[:6], observed, "validating")
        with self.assertRaises(RuntimeError):
            checked_prefix(rows, rows[:5], "active")
