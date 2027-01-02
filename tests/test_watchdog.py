"""Audit raw KVM reports without trusting their summary or pass flags alone."""
import copy
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-02-watchdog"


def read(name):
    return json.loads((ROOT / (name + ".json")).read_text())


def freezes(run):
    rows = run["kills"]
    return (run["target"] == "freeze" and len(rows) == 100 and not run["broken"]
            and run["asked"] > 100 and run["disk"]["reads"] > 0
            and not run["disk"]["errors"] and not run["disk"]["wrong"]
            and all(run["checks"].values())
            and all(row["target"] == "freeze" and row["survived"]
                    and row["prior_life"] == n and row["life"] == n + 1
                    and row["pid"] != row["successor"]
                    and (n == 1 or row["pid"] == rows[n-2]["successor"])
                    and row["noticed_ms"] >= 1400 and row["waited_ms"] >= 1000
                    for n, row in enumerate(rows, 1)))


def hangs(run):
    expected = {(point, "SIGSTOP") for point in run["points"]}
    expected.update({("exit.begun", "park worker"), ("part.written", "park worker")})
    fired = [row for row in run["deaths"] if row["reached"]]
    return (len(expected) == len(fired) == 28
            and expected == {(row["point"], row["how"]) for row in fired}
            and all(row["survived"] and not row["refused"] and row["elapsed_ms"] >= 1400 for row in fired)
            and len(run["counts"]) == 4 and all(run["checks"].values())
            and all(cpu["did"] > 1000 and not cpu["wrong"] for cpu in run["counts"]))


class Watchdog(unittest.TestCase):
    def test_campaign_and_mutations(self):
        for name, field, verify in (("kills", "kills", freezes), ("points", "deaths", hangs)):
            original = read(name)
            self.assertTrue(verify(original))
            for change in ("delete", "duplicate", "fail"):
                rows = copy.deepcopy(original)
                trials = rows[field]
                if change == "delete":
                    trials.pop()
                elif change == "duplicate":
                    trials[-1] = trials[0]
                else:
                    trials[-1]["survived"] = False
                with self.subTest(name=name, change=change):
                    self.assertFalse(verify(rows))

    def test_controls(self):
        for mode in ("guarded", "off"):
            run = read(mode)
            self.assertEqual(run["mode"], mode)
            self.assertEqual(run["before"]["boot"], run["after"]["boot"])
            self.assertGreater(run["after"]["reads"], run["before"]["reads"])
            self.assertTrue(all(run["checks"].values()))
        self.assertTrue(read("off")["checks"]["three-second receive timeout"])
        self.assertGreater(read("guarded")["writes_30s"], 100)
