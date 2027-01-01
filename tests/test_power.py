import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from experiments.power import Power
from experiments.rescue import recover, save, stopped
from experiments.watch import watch


class PowerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.file = self.root / "private"
        self.file.write_text(
            json.dumps(
                {
                    "worker": "a",
                    "host": "bmc.example.org",
                    "system": "1",
                    "uuid": "b2ea6945-d0d8-4f33-9da2-dfbbaf19676c",
                    "token": "private-value",
                }
            )
        )
        self.file.chmod(0o600)
        self.power = Power(self.file)
        self.plan = {
            "power": self.power.binding,
            "source": "vm",
            "origin": "a",
            "target": "b",
            "phase": "copied",
            "network": "private",
            "copy": "copy",
            "point": "point",
        }
        self.good = {
            "PowerState": "Off",
            "PowerRestorePolicy": "AlwaysOff",
            "Id": "1",
            "UUID": self.power.binding["uuid"],
        }

    def test_identity_and_policy(self):
        self.assertNotIn("private-value", json.dumps(self.plan))
        with patch.object(self.power, "read", return_value=self.good):
            self.power.check(self.plan, "Off")
            for key, value in [
                ("origin", "c"),
                ("target", "a"),
                ("target", None),
                ("power", {}),
            ]:
                with self.assertRaises(RuntimeError):
                    self.power.check({**self.plan, key: value}, "Off")
        for key, value in [
            ("PowerState", "On"),
            ("PowerState", "Unknown"),
            ("PowerRestorePolicy", "LastState"),
            ("Id", "2"),
            ("UUID", "00000000-0000-0000-0000-000000000000"),
        ]:
            with (
                patch.object(
                    self.power, "read", return_value={**self.good, key: value}
                ),
                self.assertRaises(RuntimeError),
            ):
                self.power.check(self.plan, "Off")

    def test_no_redirect_or_downgrade(self):
        with patch("experiments.power.http.client.HTTPSConnection") as c:
            c.return_value.getresponse.return_value.status = 302
            with self.assertRaises(RuntimeError):
                self.power.check(self.plan, "Off")
            c.return_value.request.assert_called_once()
            self.assertEqual(
                c.return_value.request.call_args.args, ("GET", "/redfish/v1/Systems/1")
            )
        with self.assertRaises(RuntimeError):
            watch(self.plan, self.root / "attempt", 1)
        self.file.chmod(0o644)
        with self.assertRaises(RuntimeError):
            Power(self.file)

    def test_interrupted_fence(self):
        save(self.root, self.plan)
        with (
            patch(
                "experiments.rescue.info",
                return_value={"id": "vm", "phase": "stopped", "on": "a"},
            ),
            patch("experiments.rescue.vx"),
            patch("experiments.rescue.made") as create,
            patch.object(
                self.power,
                "read",
                side_effect=[self.good, {**self.good, "PowerState": "On"}],
            ),
        ):
            with self.assertRaises(RuntimeError):
                stopped(self.plan)
            with self.assertRaises(RuntimeError):
                recover(self.root, "private", "b", self.power)
            create.assert_not_called()
