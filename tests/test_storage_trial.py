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
                    patch.object(trial.time, "monotonic", side_effect=[0, 31]), \
                    patch.object(trial.os, "pidfd_open") as pin:
                with self.assertRaises((TimeoutError, ValueError)), trial.pinned():
                    self.fail("unsafe target")
                pin.assert_not_called()

    def test_waits_out_stale_and_unset_mainpid(self):
        replies = iter(["12", "0", "23"])
        with patch.object(trial, "systemctl", side_effect=lambda verb, *args: next(replies) if verb == "show" else ""), \
                patch.object(trial.time, "sleep") as sleep:
            self.assertEqual(trial.start(previous=12), 23)
            self.assertEqual(sleep.call_count, 2)

    def test_stuck_old_pid_fails_closed(self):
        with patch.object(trial, "systemctl", return_value="12"), \
                patch.object(trial.time, "monotonic", side_effect=[0, 31]):
            with self.assertRaises(TimeoutError):
                trial.start(previous=12)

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
