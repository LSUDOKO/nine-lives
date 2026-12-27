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


if __name__ == "__main__":
    unittest.main()
