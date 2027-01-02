"""Failure injection for the offline receipt checker. All load rows here are synthetic."""

import gzip
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from experiments.pg_chain import ec2, traffic
from experiments.pg_chain.verify import audit

BASE = Path(__file__).resolve().parents[1] / "evidence/2027-01-02-pg-chain/repeat.json"


class Traffic(unittest.TestCase):
    def setUp(self):
        r = json.loads(BASE.read_text())
        rows = [[i, 12, 1000 + i, 2000 + i, f"t{i}"] for i in range(1, 17)]
        r.update(load_writers=16, receipts=rows, ledger=deepcopy(rows), total=192)
        for i, t in enumerate(r["turns"]):
            t.update(
                before=[4 * i] * 16,
                armed=[4 * i + 1] * 16,
                resumed=[4 * i + 2] * 16,
                after=[4 * i + 3] * 16,
                sample_s=5,
            )
        self.r = r
        audit(r)

    def test_require_all_writers(self):
        for change in [
            lambda r: r["turns"][0]["after"].__setitem__(15, 2),
            lambda r: r["turns"][1]["armed"].__setitem__(4, 4),
            lambda r: r["turns"][0].update(sample_s=4),
            lambda r: r["turns"][2]["before"].pop(),
            lambda r: r["ledger"][1].__setitem__(1, 11),
            lambda r: r.update(total=193),
            lambda r: r.update(environment="unrecognized"),
            lambda r: r["receipts"].pop(),
        ]:
            bad = deepcopy(self.r)
            change(bad)
            with (
                self.subTest(line=change.__code__.co_firstlineno),
                self.assertRaises(RuntimeError),
            ):
                audit(bad)

    def test_no_reused_connections(self):
        for col in (2, 3, 4):
            bad = deepcopy(self.r)
            for key in ("ledger", "receipts"):
                bad[key][0][col] = bad[key][1][col]
            with self.assertRaises(RuntimeError):
                audit(bad)

    def test_no_extra_missing_or_reordered_acknowledgements(self):
        lines = [
            f"{w}\t{n}|{pid}|{port}|{token}\n"
            for w, count, pid, port, token in self.r["ledger"]
            for n in range(1, count + 1)
        ]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "receipts.gz"
            with gzip.open(path, "wt") as out:
                out.writelines(lines)
            traffic.replay(self.r, path)
            for bad in (lines[:-1], lines + [lines[-1]], lines[::-1]):
                with gzip.open(path, "wt") as out:
                    out.writelines(bad)
                with self.assertRaises(RuntimeError):
                    traffic.replay(self.r, path)

    def test_ec2_needs_separate_boots_and_final_termination(self):
        with (
            patch.object(ec2, "ssh", return_value="same"),
            self.assertRaises(RuntimeError),
        ):
            ec2.boot_ids()
        r = self.r
        r.update(
            environment="ec2",
            instances={n: "i-" + str(i).zfill(17) for i, n in enumerate(ec2.NODES)},
            host_boot_ids={n: f"boot-{n}" for n in ec2.NODES},
            final_states={
                n: "terminated" if i < 3 else "running" for i, n in enumerate(ec2.NODES)
            },
        )
        for t in r["turns"]:
            t.update(instance=r["instances"][t["old"]], observed_state="shutting-down")
        audit(r)
        for state in ("stopped", "running", "shutting-down"):
            r["final_states"]["pg2"] = state
            with self.assertRaises(RuntimeError):
                audit(r)
