"""The operator's tool against monitors made up of small processes."""
import importlib.machinery, importlib.util, json, os, signal, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path

loader = importlib.machinery.SourceFileLoader("ninelives", str(Path(__file__).parent.parent / "ninelives"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("ninelives", loader))
loader.exec_module(tool)


class Tool(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        tool.RUN = Path(self.folder.name)
        self.started = []
        self.addCleanup(lambda: [one.kill() or one.wait() for one in self.started])

    def started_one(self, name=None):
        code = "import time" + (f"; open('/proc/self/comm', 'w').write('{name}')" if name else "") + "; print(1, flush=True); time.sleep(60)"
        one = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE)
        one.stdout.readline()
        one.stdout.close()
        self.started.append(one)
        return one.pid

    def say(self, machine, life=1, deaths=(), keeper=None, monitor=None):
        said = dict(machine=machine, monitor=monitor or self.started_one(), keeper=keeper or self.started_one("virtax-keeper"), life=life, deaths=list(deaths))
        path = tool.RUN / f"vmm.{machine}.lives"
        path.with_suffix(".new").write_text(json.dumps(said))
        path.with_suffix(".new").rename(path)
        return said

    def death(self, standstill_us=8500, renewed=False):
        return dict(pid=7, at_ns=time.clock_gettime_ns(time.CLOCK_MONOTONIC) - 90 * 10**9, standstill_us=standstill_us, renewed=renewed, failed=0)

    def test_status_of_nothing(self):
        self.assertIn("No machine", tool.status())

    def test_status_says_life_and_standstill(self):
        self.say("mch_a1", life=2, deaths=[self.death()])
        said = tool.status()
        self.assertIn("mch_a1", said)
        self.assertIn("8.5 ms", said)
        self.assertIn("1 min ago", said)

    def test_a_machine_is_found_by_its_beginning_if_it_is_the_only_one(self):
        self.say("mch_a1")
        self.say("mch_a2")
        self.assertEqual(tool.machine("a1")["machine"], "mch_a1")
        for asked in ("a", "b"):
            with self.assertRaises(tool.Refused):
                tool.machine(asked)

    def test_history_counts_the_lives_that_are_not_listed(self):
        self.say("mch_a1", life=70, deaths=[self.death(1000), self.death(3000), self.death(2000)])
        said = tool.history(tool.machine("a1"))
        self.assertIn("66 earlier", said)
        self.assertIn("half stood still for 2.0 ms at most, the longest 3.0 ms", said)

    def test_history_says_the_disk_s_wait_and_what_was_refused(self):
        self.say("mch_a1", life=3, deaths=[self.death(), dict(self.death(), disks_us=21400, refused=1)])
        said = tool.history(tool.machine("a1"))
        self.assertIn("21.4 ms", said)
        self.assertIn("1 of its writes crashed the monitor", said)

    def test_a_kill_waits_for_the_next_life(self):
        before = self.say("mch_a1")
        threading.Timer(0.2, lambda: self.say("mch_a1", life=2, deaths=[self.death()], keeper=before["keeper"])).start()
        self.assertIn("life 2", tool.kill(tool.machine("a1")))
        self.assertEqual(self.started[0].wait(5), -signal.SIGKILL)

    def test_a_keeper_made_after_the_named_one_is_found(self):
        again = self.started_one("virtax-keeper")  # A child of this process, which stands for the monitor.
        self.say("mch_a1", keeper=self.started_one(), monitor=os.getpid())
        one = tool.machine("a1")
        self.assertEqual((one["keeper"], one["kept"]), (again, True))

    def test_no_monitor_is_ended_without_a_keeper(self):
        said = self.say("mch_a1", keeper=self.started_one())
        with self.assertRaises(tool.Refused):
            tool.kill(tool.machine("a1"))
        self.assertIsNotNone(tool.process(said["monitor"]))

    def test_only_a_virtax_vmm_is_installed(self):
        with self.assertRaises(tool.Refused):
            tool.install("/bin/true")

    def server(self, release):
        """This server is installed with a release of virtax, whose installer puts its own monitor in place."""
        folder = tool.RUN
        tool.MONITOR, tool.OWN, tool.RECORD = folder / "virtax-vmm", folder / "virtax-vmm.virtax", folder / "record"
        tool.MONITOR.write_text(f"virtax {release}")
        tool.RECORD.write_text(f"{release}\n{tool.digest(tool.MONITOR)} {tool.MONITOR}\n")

    def build(self, release):
        path = tool.RUN / f"build-{release}"
        path.write_text(f"#!/bin/sh\necho '--orders'\necho 'Nine Lives, for virtax {release}.'\n")
        path.chmod(0o755)
        return path

    def test_undo_puts_back_the_monitor_of_the_release_that_runs(self):
        self.server("0.1.23")
        tool.install(self.build("0.1.23"))
        self.assertIn("Nine Lives", tool.MONITOR.read_text())
        self.server("0.1.25")
        tool.install(self.build("0.1.25"))
        tool.install(self.build("0.1.25"))
        tool.undo()
        self.assertEqual(tool.MONITOR.read_text(), "virtax 0.1.25")
        self.assertFalse(tool.OWN.exists())

    def test_undo_after_an_upgrade_leaves_the_newer_monitor(self):
        self.server("0.1.23")
        tool.install(self.build("0.1.23"))
        self.server("0.1.25")
        tool.undo()
        self.assertEqual(tool.MONITOR.read_text(), "virtax 0.1.25")
        self.assertFalse(tool.OWN.exists())

    def test_undo_says_so_when_virtax_s_own_monitor_was_not_kept(self):
        self.server("0.1.25")
        tool.MONITOR.write_bytes(self.build("0.1.25").read_bytes())
        with self.assertRaises(tool.Refused):
            tool.undo()

    def test_undo_does_not_put_back_a_monitor_of_another_release(self):
        self.server("0.1.23")
        tool.install(self.build("0.1.23"))
        self.server("0.1.25")
        tool.MONITOR.write_bytes(self.build("0.1.25").read_bytes())  # As a tool that knew no releases left it.
        with self.assertRaises(tool.Refused):
            tool.undo()

    def test_a_build_for_another_release_is_installed_only_if_asked_twice(self):
        self.server("0.1.25")
        with self.assertRaisesRegex(tool.Refused, "0.1.23.*0.1.25"):
            tool.install(self.build("0.1.23"))
        self.assertEqual(tool.MONITOR.read_text(), "virtax 0.1.25")
        tool.install(self.build("0.1.23"), anyway=True)
        self.assertIn("0.1.23", tool.MONITOR.read_text())


if __name__ == "__main__":
    unittest.main()
