"""Recompute continuity from the raw notes, including deliberate bad records."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from experiments.pg_pair import audit as pair_audit

from experiments.pg_loss import audit

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-02-postgres"


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text())


class PostgreSQL(unittest.TestCase):
    def test_postgres(self):
        for mode in ("held", "loss"):
            record = read(mode)
            self.assertTrue(record["passed"])
            self.assertEqual(record["mode"], mode)
            audit(record)
            for corrupt in (
                lambda r: r["acks"].pop(),
                lambda r: r["acks"].__setitem__(4, r["acks"][3]),
                lambda r: r["open"].pop(),
                lambda r: r["failure"].update(exits=1),
                lambda r: r["before_retry"].pop(),
                lambda r: r["wallets"][0].__setitem__(1, 0),
                lambda r: r["after_restart"].pop(),
                lambda r: r.update(integrity="skipped"),
                lambda r: r.update(fsync="off"),
                lambda r: r.update(retry=["applied", "conflict", "applied"]),
                lambda r: r.update(sessions_after=[], phase="running"),
            ):
                bad = deepcopy(record)
                corrupt(bad)
                with (
                    self.subTest(mode=mode, line=corrupt.__code__.co_firstlineno),
                    self.assertRaises(RuntimeError),
                ):
                    audit(bad)

    def test_separate_installations(self):
        reports = (
            read("source"),
            read("destination"),
            [
                json.loads(line)
                for line in (ROOT / "ack.jsonl").read_text().splitlines()
            ],
        )
        pair_audit(*reports)
        for corrupt in (
            lambda a, b, w: a["loss"].update(monitors=[]),
            lambda a, b, w: b.update(boot=a["boot"]),
            lambda a, b, w: b["epochs"].__setitem__(0, 2),
            lambda a, b, w: b["ledger"].pop(),
            lambda a, b, w: b["acks"].pop(),
            lambda a, b, w: a["open"].pop(),
            lambda a, b, w: w.pop(),
            lambda a, b, w: w[1][1].__setitem__(1, w[1][1][0]),
        ):
            bad = deepcopy(reports)
            corrupt(*bad)
            with (
                self.subTest(line=corrupt.__code__.co_firstlineno),
                self.assertRaises(RuntimeError),
            ):
                pair_audit(*bad)
