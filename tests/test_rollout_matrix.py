"""Exercise the real rollout loop with deterministic handoff and guest outcomes."""
import io
import itertools
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from test_ninelives import tool


class RolloutMatrix(unittest.TestCase):
    def test_every_three_guest_order_stops_at_first_fault(self):
        outcomes = ("ok", "precheck", "fallback", "reboot", "over_pause", "over_ready", "keeper_change")
        names = ["mch_a", "mch_b", "mch_c"]
        explored = 0
        for sequence in itertools.product(outcomes, repeat=len(names)):
            faults = dict(zip(names, sequence))
            current = {name: dict(machine=name, monitor=i, life=1, keeper=i+10, kept=True,
                                  alive=True, outdated=True) for i, name in enumerate(names, 1)}
            sent = []
            clock = 0

            def handoff(one, signal):
                nonlocal clock
                name = one["machine"]
                sent.append(name)
                fault = faults[name]
                clock += 100_000_000 + (fault == "over_ready")
                now = dict(one, monitor=one["monitor"]+100, life=2, outdated=fault == "fallback")
                current[name] = now
                death = dict(pid=one["monitor"], renewed=True, failed=0,
                             standstill_us=10_000 + (fault == "over_pause"))
                return now, death

            def probe(one, path, stage):
                name = one["machine"]
                fault = faults[name]
                if stage == "before" and fault == "precheck":
                    raise tool.Refused("precheck")
                if stage == "after" and fault == "keeper_change":
                    current[name] = dict(one, keeper=999)
                return b"changed" if stage == "after" and fault == "reboot" else b"same"

            # A precheck fault blocks the current signal. All other faults
            # are discovered after it. No suffix of the plan may be touched.
            stop = next((i for i, f in enumerate(sequence) if f != "ok"), len(names))
            count = stop + int(stop < len(names) and sequence[stop] != "precheck")
            with self.subTest(sequence=sequence), redirect_stdout(io.StringIO()), \
                    patch.object(tool, "MONITOR", Path(__file__)), \
                    patch.object(tool, "machine", current.__getitem__), \
                    patch.object(tool, "end", handoff), patch.object(tool, "guest_check", probe), \
                    patch.object(tool.time, "monotonic_ns", lambda: clock):
                args = ["--guest-check", "/probe", "--max-pause-ms", "10", "--max-ready-ms", "100", *names]
                if stop == len(names):
                    self.assertEqual(tool.renew(args), 0)
                else:
                    with self.assertRaises(tool.Refused):
                        tool.renew(args)
                self.assertEqual(sent, names[:count])
                explored += 1
        self.assertEqual(explored, 343)

    def test_both_hosted_trials_record_all_six_guests(self):
        folder = Path(__file__).resolve().parents[1] / "evidence/2026-12-29-readiness"
        for trial, checks in (("renew", 7), ("upgrade", 8)):
            report = json.loads((folder / (trial + ".json")).read_text())
            self.assertEqual(report["machines"], 6)
            self.assertEqual(len(report["ready_ns"]), 6)
            self.assertEqual(len(report["standstill_ms"]), 6)
            self.assertEqual(len(report["checks"]), checks)
            self.assertTrue(all(value is True for value in report["checks"].values()))
            for ns in report["ready_ns"].values():
                self.assertTrue(0 < ns <= 10_000_000_000)
            for ms in report["standstill_ms"]:
                self.assertTrue(0 < ms <= 5000)
