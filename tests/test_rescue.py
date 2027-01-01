import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from experiments import rescue


class RecoveryCommand(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.record = {
            "source": "a",
            "phase": "ready",
            "disk": "disk",
            "point": "point",
        }
        rescue.save(self.path, self.record)

    @patch("experiments.rescue.made")
    @patch("experiments.rescue.vx")
    @patch("experiments.rescue.info")
    def test_wrong_snapshot(self, info, vx, made):
        info.return_value = {"id": "a", "phase": "stopped"}
        data = {"id": "point", "of": "a", "ready": True, "disks": [{"disk": "disk"}]}
        for invalid in [
            {"id": "other"},
            {"of": "other"},
            {"ready": False},
            {"doubtful": "yes"},
            {"disks": []},
            {"disks": [{"disk": "other"}]},
        ]:
            vx.return_value = json.dumps(data | invalid)
            with self.assertRaises(RuntimeError):
                rescue.recover(self.path, "network", "target")
        made.assert_not_called()

    @patch("experiments.rescue.made")
    @patch("experiments.rescue.vx")
    @patch("experiments.rescue.info")
    def test_lost_create(self, info, vx, made):
        info.return_value = {"id": "a", "phase": "stopped"}
        vx.return_value = json.dumps(
            {"id": "point", "of": "a", "ready": True, "disks": [{"disk": "disk"}]}
        )
        made.side_effect = ["copy", TimeoutError()]
        with self.assertRaises(TimeoutError):
            rescue.recover(self.path, "network", "target")
        with self.assertRaisesRegex(RuntimeError, "uncertain"):
            rescue.recover(self.path, "network", "target")
        self.assertEqual(made.call_count, 2)
