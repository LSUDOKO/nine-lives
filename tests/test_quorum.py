import itertools
import sqlite3
import tempfile
import unittest
from pathlib import Path

from experiments.council.protocol import select
from experiments.council.voter import vote
from experiments.watch import elect


class Quorum(unittest.TestCase):
    def test_all_intersections(self):
        for first, second in itertools.product(
            itertools.combinations(range(3), 2), repeat=2
        ):
            voters = [sqlite3.connect(":memory:") for _ in range(3)]
            for db in voters:
                self.addCleanup(db.close)
            for member in first:
                vote(voters[member], "prepare", 1, 1)
                vote(voters[member], "accept", 1, 1, "hidden")
            receipts = {i: vote(voters[i], "prepare", 1, 2) for i in second}
            self.assertEqual(select(receipts, 1, 2), "hidden")
            for i in second:
                self.assertFalse(vote(voters[i], "accept", 1, 1, "late")[0])

    def test_promise_survives_reboot(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "witness"
            db = sqlite3.connect(file)
            vote(db, "prepare", 3, 1)
            vote(db, "accept", 3, 1, "saved")
            vote(db, "prepare", 3, 5)
            db.close()
            db = sqlite3.connect(file)
            self.addCleanup(db.close)
            self.assertEqual(vote(db, "prepare", 3, 1), [False, 3, 5, 1, "saved"])
            self.assertEqual(vote(db, "prepare", 3, 5), [True, 3, 5, 1, "saved"])
            self.assertTrue(vote(db, "accept", 3, 5, "saved")[0])
            self.assertFalse(vote(db, "accept", 3, 5, "other")[0])

    def test_invalid_certificate(self):
        receipt = [True, 2, 3, 1, "hidden"]
        for replies in [
            {0: receipt},
            {0: receipt, 4: receipt},
            {0: receipt, 1: [True, 2, 3, 1, "other"]},
            {0: receipt, 1: [True, 3, 3, 1, "hidden"]},
            {0: receipt, 1: [False, 2, 3, 1, "hidden"]},
        ]:
            with self.assertRaises(ValueError):
                select(replies, 2, 3)
        with self.assertRaises(ValueError):
            select({0: receipt, 1: receipt}, 2, 3, "hidden")

    def test_election_races(self):
        for first in itertools.product(("east", "west"), repeat=3):
            tally = {"east": 0, "west": 0}
            for owner in first:
                db = sqlite3.connect(":memory:")
                self.addCleanup(db.close)
                self.assertTrue(elect(db, "vm", "plan", None))
                self.assertTrue(elect(db, "vm", "plan", owner))
                self.assertFalse(elect(db, "vm", "substituted", owner))
                self.assertFalse(elect(db, "vm", "plan", None))
                for name in tally:
                    tally[name] += elect(db, "vm", "plan", name)
            self.assertEqual(sum(n >= 2 for n in tally.values()), 1)


class RecordedProof(unittest.TestCase):
    def test_invalid_checkpoint(self):
        from experiments.check_quorum import council, read

        for field in ("memory", "vote", "placement"):
            records = [read(f"53187934872-node-{i}") for i in range(3)]
            if field == "memory":
                for r in records[1:]:
                    r["learned"][-1]["ram"] = "ff" * 4096
            elif field == "vote":
                records[1]["votes"].pop()
            else:
                records[2]["ran"].append(3)
            with self.assertRaises(ValueError):
                council(records)

    def test_wrong_retry(self):
        from experiments.check_quorum import race, read

        reports = [read(f"53188059615-cpu-{i}") for i in range(2)]
        for r in reports:
            pair, _, _ = r["log"][0]
            r["log"][0][1] = pair[1]
        with self.assertRaises(ValueError):
            race(*reports)

    def test_invalid_restore(self):
        from experiments.check_quorum import read, watch

        for field in ("identity", "overlap"):
            r = read("53187146137-watch")
            if field == "identity":
                r["after"][0] = "another boot"
            else:
                winner, loser = sorted(r["watchers"], key=lambda w: -len(w["votes"]))
                loser["votes"] = winner["votes"][:1]
            with self.assertRaises(RuntimeError):
                watch(r)

    def test_archived_runs(self):
        import contextlib
        import io

        from experiments.check_quorum import main

        with contextlib.redirect_stdout(io.StringIO()):
            main()
