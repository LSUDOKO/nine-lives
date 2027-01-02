"""Tamper with the recorded client-side evidence, leaving the pass flag set."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from experiments.pg_chain.verify import audit

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-02-pg-chain"


class Chain(unittest.TestCase):
    def test_kept_and_broken_identities(self):
        record = json.loads((ROOT / "chain.json").read_text())
        self.assertIs(record["passed"], True)
        audit(record)
        for change in (
            lambda r: r["client"].pop(),
            lambda r: r["turns"][1]["sessions"].pop(),
            lambda r: r["turns"][2].update(boot="another boot"),
            lambda r: r["turns"][1].update(old="pg1"),
            lambda r: r["turns"][0].update(active=[0]),
            lambda r: r["removed"].pop(),
            lambda r: r["wallets"][0].__setitem__(1, 10000),
            lambda r: r["payments"][3].__setitem__(3, 0),
            lambda r: r["payments"].pop(),
            lambda r: r.update(clean=False),
        ):
            bad = deepcopy(record)
            change(bad)
            with (
                self.subTest(line=change.__code__.co_firstlineno),
                self.assertRaises(RuntimeError),
            ):
                audit(bad)
        for index, row in enumerate(record["client"]):
            if row[0] == "live":
                for col in (3, 4, 5, 6):
                    bad = deepcopy(record)
                    bad["client"][index][col] += "0"
                    with (
                        self.subTest(index=index, col=col),
                        self.assertRaises(RuntimeError),
                    ):
                        audit(bad)

    def test_repeat(self):
        record = json.loads((ROOT / "repeat.json").read_text())
        self.assertIs(record["passed"], True)
        self.assertEqual(record["environment"], "namespaces")
        self.assertNotEqual(
            record["boot"], json.loads((ROOT / "chain.json").read_text())["boot"]
        )
        audit(record)

    def test_no_standby(self):
        record = json.loads((ROOT / "unprotected.json").read_text())
        self.assertIs(record["removed"], True)
        self.assertEqual(record["no_progress_seconds"], 15)
        self.assertEqual(record["before"], record["after"])
        self.assertEqual(len(record["before"]), 48)
        for label in ("start", "ack", "open"):
            self.assertEqual(
                sorted(
                    int(line.split("|")[1])
                    for line in record["before"]
                    if line.startswith(label + "|")
                ),
                list(range(1, 17)),
            )
