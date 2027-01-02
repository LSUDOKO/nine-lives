"""The archived trials of `ninelives guard`: three losses each, and no check that failed."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-02-guarded"


class Guarded(unittest.TestCase):
    def test_every_trial(self):
        asked = 0
        for size, shape in (("small", (1, "256M", 0)), ("big", (4, "4G", 1536))):
            for trial in range(1, 6):
                r = json.loads((ROOT / f"{size}-{trial}.json").read_text())
                self.assertEqual((r["cpus"], r["memory"], r["filled_mib"]), shape)
                self.assertTrue(r["checks"] and all(r["checks"].values()))
                self.assertEqual([turn["lost"] for turn in r["turns"]], ["pg1", *(turn["now"] for turn in r["turns"][:2])])
                self.assertEqual((r["disk"]["wrong"], r["disk"]["errors"]), (0, []))
                asked += r["asked"]
        self.assertEqual(asked, 39701)
