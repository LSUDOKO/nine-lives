import io
import json
import runpy
import signal
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from prove import storage_trial as trial


class StorageTrial(unittest.TestCase):
    def test_invalid_main_pid_never_signalled(self):
        for pid in ("-1", "0", "1", ""):
            with self.subTest(pid=pid), patch.object(trial, "systemctl", return_value=pid), \
                    patch.object(trial.os, "pidfd_open") as pin:
                with self.assertRaises((RuntimeError, ValueError)), trial.pinned():
                    self.fail("unsafe target")
                pin.assert_not_called()

    def test_changed_service_releases_handle_without_signalling(self):
        with patch.object(trial, "start", return_value=12), patch.object(trial, "main_pid", return_value=13), \
                patch.object(trial.os, "pidfd_open", return_value=41), patch.object(trial.os, "close") as close:
            with self.assertRaisesRegex(RuntimeError, "changed"), trial.pinned():
                self.fail("stale target")
            close.assert_called_once_with(41)

    def test_only_verified_descriptor_is_signalled(self):
        with patch.object(trial, "systemctl", return_value="12"), patch.object(trial.os, "pidfd_open", return_value=41), \
                patch.object(trial.os, "close") as close, patch.object(signal, "pidfd_send_signal") as send:
            with trial.pinned() as (pid, fd):
                self.assertEqual(pid, 12)
                trial.inject(fd)
            send.assert_called_once_with(41, signal.SIGKILL)
            close.assert_called_once_with(41)

    def test_greeting_timer_is_cancelled_on_good_and_broken_streams(self):
        folder = Path(__file__).resolve().parents[1] / "prove"
        with patch.object(sys, "path", [str(folder), *sys.path]):
            sync = runpy.run_path(str(folder / "kills"))["synchronize"]
        for valid in (True, False):
            client = Mock()
            client.stdout = io.StringIO('{"began": 1}\n' + ('{"now": 1}\n' * (20 if valid else 19)))
            with patch("threading.Timer") as timer:
                if valid:
                    self.assertEqual(sync(client)[0], 1)
                else:
                    with self.assertRaises(json.JSONDecodeError):
                        sync(client)
                timer.assert_called_once_with(120, client.kill)
                timer.return_value.cancel.assert_called_once()
