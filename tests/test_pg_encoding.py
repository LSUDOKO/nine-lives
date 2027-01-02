"""Synthetic crossover data exercise the comparison independently of KVM."""

import unittest

from experiments.pg_chain.encoding import summarize


def cohort():
    runs = []
    for i in range(1, 6):
        turns = []
        for n in range(1, 4):
            compressed = (i + n) % 2 == 0
            turns.append(
                {
                    "compressed": compressed,
                    "sample_s": 5,
                    "before": [10] * 16,
                    "armed": [30 if compressed else 20] * 16,
                    "resources": [
                        {"cpu_us": 123, "bytes": 456},
                        {"cpu_us": 8123, "bytes": 16456},
                    ],
                }
            )
        runs.append(
            {"trial": i, "boot": f"guest-{i}", "host_boot": f"host-{i}", "turns": turns}
        )
    return runs


class Crossover(unittest.TestCase):
    def test_same_weight_per_runner(self):
        rows = cohort()
        rows[0]["turns"][0]["armed"] = [3000] * 16
        result = summarize(rows)["median_ratio"]
        self.assertEqual(result["writes_s"], 2)
        self.assertEqual(result["cpu_us_per_write"], 0.5)
        self.assertEqual(result["bytes_per_write"], 0.5)
        self.assertEqual(result["MB_s"], 1)
        self.assertEqual(result["cpu_cores"], 1)

    def test_no_repeated_or_incomplete_trials(self):
        for change in (
            lambda r: r.pop(),
            lambda r: r[0].update(trial=2),
            lambda r: r[1].update(host_boot="host-1"),
            lambda r: r[2].update(boot="guest-1"),
            lambda r: r[0]["turns"].pop(),
            lambda r: r[0]["turns"][0].update(compressed=False),
            lambda r: r[0]["turns"][1]["resources"][1].update(bytes=0),
        ):
            rows = cohort()
            change(rows)
            with (
                self.subTest(line=change.__code__.co_firstlineno),
                self.assertRaises(RuntimeError),
            ):
                summarize(rows)
