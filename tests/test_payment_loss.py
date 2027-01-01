"""Run the paired-loss verifier against an explicitly synthetic process history."""
import json
from pathlib import Path
import unittest

from experiments.payment_loss import verify


class PaymentLoss(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        # Reuse real ledger decisions. The PIDs below are only a verifier fixture.
        self.record = json.loads((root / "evidence/2027-01-01-retry/transactions.json").read_text())
        self.record["mode"] = "held"
        self.events = self.record["events"] + self.record["retry_events"]
        for i, row in enumerate(self.events):
            row["monitor"] = 101 + i
            if i:
                row["previous"] = 100 + i
            if row["action"] == "kill":
                row.update(keeper=201+i, members=[100+i, 201+i], exits=2)

    def test_valid_history(self):
        verify(self.record)

    def test_ownership_and_ledger_corruption(self):
        for row in self.events:
            if row["action"] != "kill":
                continue
            for key, bad in (("exits", 1), ("members", row["members"] + [999]),
                             ("previous", 900), ("monitor", row["previous"]),
                             ("keeper", row["monitor"])):
                with self.subTest(number=row["number"], key=key):
                    original = row[key]
                    row[key] = bad
                    with self.assertRaises(RuntimeError):
                        verify(self.record)
                    row[key] = original
        self.record["result"]["retries"][-1]["balances"] = [9098, 902]
        with self.assertRaises(ValueError):
            verify(self.record)

    def test_missing_control_is_never_a_pass(self):
        from experiments.replay_payments import audit

        stop = dict(number=2, action="kill", phase="rollback", previous=50,
                    keeper=51, members=[50, 51], exits=2, stopped=True)
        control = dict(mode="control", expected_loss=True, passed=False, server="s", observer="o",
                       retry_events=[], events=[dict(number=1, action="control", phase="committed",
                                                     life=1, monitor=50), stop])
        self.assertEqual(audit(self.record, control)["paired_losses"], [2, 3, 4, 7, 9])
        for change in (dict(stopped=False), dict(exits=1), dict(members=[51]), dict(previous=72)):
            bad = dict(control, events=[control["events"][0], dict(stop, **change)])
            with self.assertRaises(ValueError):
                audit(self.record, bad)
        with self.assertRaises(ValueError):
            audit(self.record, dict(control, events=[]))


class ArchivedPayments(unittest.TestCase):
    def test_two_release_pairs(self):
        from experiments.replay_payments import audit
        root = Path(__file__).resolve().parents[1] / "evidence/2027-01-01-payment-loss"
        for directory in (root, root / "0.1.25"):
            with self.subTest(directory=directory):
                summary = audit(*(json.loads((directory / f"{mode}.json").read_text())
                                  for mode in ("held", "control")))
                self.assertEqual(summary["final_balances_cents"], [9099, 901])
                self.assertEqual(summary["control_stopped_at"], 2)
