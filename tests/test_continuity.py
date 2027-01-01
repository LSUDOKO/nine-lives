import json
import unittest
from pathlib import Path

from experiments.continuity import audit


class Continuity(unittest.TestCase):
    def test_witness(self):
        raw = (
            Path(__file__).resolve().parents[1]
            / "evidence/2027-01-01-bank/concurrent.json"
        ).read_text()
        audit(json.loads(raw))
        for mutation in (
            lambda r: r["acks"].pop(),
            lambda r: r["messages"].pop(),
            lambda r: r["ledger"].append([6, 102]),
            lambda r: r["events"][1].update(exits=1),
            lambda r: r["events"][2].update(failed=0),
            lambda r: r.update(fenced="false"),
            lambda r: r.update(boot_after="new"),
            lambda r: r.update(sessions=[r["backend"]] * 2),
            lambda r: r.update(balances=[0, 10000]),
        ):
            r = json.loads(raw)
            mutation(r)
            with self.assertRaises(RuntimeError):
                audit(r)
