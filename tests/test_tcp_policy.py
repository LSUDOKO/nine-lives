from unittest import TestCase
from unittest.mock import Mock

from benchmarks.roundtrip import plan
from benchmarks.roundtrip_guest import timers


class SocketTimers(TestCase):
    def test_both_options_restored_between_windows(self):
        conn = Mock()
        settings = {45: 200000, 46: 200000}
        conn.getsockopt.side_effect = lambda level, option: settings[option]
        conn.setsockopt.side_effect = lambda level, option, value: settings.update({option: value})
        original = None
        schedule = plan(True, "transport")
        self.assertEqual(len(schedule), 60)
        for action, mode in schedule:
            self.assertEqual(schedule.count((action, mode)), 10)
            original, actual = timers(conn, mode, original)
            self.assertEqual(original, (200000, 200000))
            self.assertEqual(actual, {"tcp-stock": original, "tcp-20": (20000, 8000),
                                      "tcp-40": (40000, 8000)}[mode])

    def test_wrong_kernel_readback_stops_the_trial(self):
        conn = Mock()
        conn.getsockopt.return_value = 200000
        with self.assertRaises(RuntimeError):
            timers(conn, "tcp-20", None)
