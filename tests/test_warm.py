"""Replay observations and require consistent records when the VM disappears."""

import gzip
import json
import unittest
from pathlib import Path

from experiments.warm import audit

ROOT = Path(__file__).resolve().parents[1] / "evidence/2027-01-01-warm"


def read(name):
    with gzip.open(ROOT / (name + ".json.gz")) as f:
        return json.load(f)


class WarmPoint(unittest.TestCase):
    def test_recorded_latency(self):
        for attempt in (1, 2, 3):
            r = read(f"attempt-{attempt}")
            self.assertIs(r["passed"], True)
            self.assertEqual(audit(r), r["latency"])

    def test_initialization_failures(self):
        for name in ("initialization-failure", "standby-initialization-failure"):
            self.assertEqual(read(name), {"passed": False})

    def test_preconnected(self):
        for i in range(1, 4):
            r = read(f"ready-{i}")
            self.assertIs(r["preconnected"], True)
            self.assertIs(r["passed"], True)
            self.assertEqual(audit(r), r["latency"])

    def test_negative_controls(self):
        for damage in ("reboot", "stale", "partial", "skipped", "wrong_total"):
            with self.subTest(damage=damage):
                r = read("attempt-1")
                if damage == "reboot":
                    r["clone"][0] = "different"
                if damage == "stale":
                    r["load"][2] = r["load"][1]
                if damage == "partial":
                    r["bridge"]["fence"] -= 1
                if damage == "skipped":
                    r["orders"].pop(50)
                if damage == "wrong_total":
                    r["answers"][40][1] += 1
                with self.assertRaises(RuntimeError):
                    audit(r)

    def test_threshold_inclusive(self):
        r = read("attempt-1")
        r["answers"][0][2] = 100000000
        self.assertEqual(audit(r)["over_100"], 1)


class Placement(unittest.TestCase):
    def test_bad_placement(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from experiments import standby

        for fault in (
            "wrong-worker",
            "duplicate-ip",
            "shared-disk",
            "same-worker",
            "stopped",
            "ok",
        ):
            with self.subTest(fault=fault), TemporaryDirectory() as folder:
                state = {"origin": "a", "source": "1", "disk": "d", "point": "p"}
                original = {"phase": "running", "on": "a", "id": "1"}
                clone = {
                    "phase": "stopped" if fault == "stopped" else "running",
                    "on": "c" if fault == "wrong-worker" else "b",
                    "id": "2",
                }
                with (
                    patch.object(standby, "capture", return_value=state),
                    patch.object(standby, "boot_disk", return_value="d"),
                    patch.object(
                        standby,
                        "made",
                        side_effect=["d" if fault == "shared-disk" else "e", "2"],
                    ) as made,
                    patch.object(standby, "vx"),
                    patch.object(standby, "info", side_effect=[original, clone]),
                    patch.object(
                        standby,
                        "address",
                        side_effect=[
                            "ip1",
                            "ip1" if fault == "duplicate-ip" else "ip2",
                        ],
                    ),
                ):
                    if fault == "ok":
                        self.assertEqual(
                            standby.prepare(Path(folder), "1", "n", "b")["phase"],
                            "paired",
                        )
                        self.assertEqual(made.call_args.args[-2:], ("--on", "b"))
                    else:
                        with self.assertRaises(RuntimeError):
                            standby.prepare(
                                Path(folder),
                                "1",
                                "n",
                                "a" if fault == "same-worker" else "b",
                            )


class ListenerOrder(unittest.TestCase):
    def test_failed_preconnect_never_advertises(self):
        import runpy
        from unittest.mock import MagicMock, patch

        guard = ROOT.parents[1] / "experiments/tcp_guard.py"
        command = [
            str(guard),
            "--primary",
            "127.0.0.1:7000",
            "--replica",
            "127.0.0.2:7000",
            "--preconnect",
        ]
        first = MagicMock()
        with (
            patch("sys.argv", command),
            patch("socket.create_server") as listen,
            patch(
                "socket.create_connection", side_effect=[first, ConnectionRefusedError]
            ),
            self.assertRaises(ConnectionRefusedError),
        ):
            runpy.run_path(str(guard), run_name="__main__")
        listen.assert_not_called()
        first.__exit__.assert_called_once()
