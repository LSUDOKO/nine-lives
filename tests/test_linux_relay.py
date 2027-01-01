import gzip
import json
import unittest
from pathlib import Path

from experiments.linux.move import audit


def pair():
    root = Path(__file__).resolve().parents[1] / "evidence/2027-01-01-warm"
    for name in ("source", "destination"):
        with gzip.open(root / (name + ".json.gz")) as f:
            yield json.load(f)


class LinuxRelay(unittest.TestCase):
    def test_recorded(self):
        audit(*pair())

    def test_divergence(self):
        for damage in ("same", "lost", "boot", "replayed", "epoch", "time"):
            with self.subTest(damage=damage):
                a, b = pair()
                if damage == "same":
                    b["boot"] = a["boot"]
                if damage == "lost":
                    b["checkpoint"].pop()
                if damage == "boot":
                    b["states"][-1][0] = "unknown"
                if damage == "replayed":
                    a["withheld"][-1] += 17
                if damage == "epoch":
                    b["ledger"][5][1] = 1
                if damage == "time":
                    b["elapsed_ns"] = b["resume_ns"] - 1
                with self.assertRaises(RuntimeError):
                    audit(a, b)
