"""The operator's tool against monitors made up of small processes."""
import importlib.machinery, importlib.util, json, os, signal, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch

loader = importlib.machinery.SourceFileLoader("ninelives", str(Path(__file__).parent.parent / "ninelives"))
tool = importlib.util.module_from_spec(importlib.util.spec_from_loader("ninelives", loader))
loader.exec_module(tool)


class Tool(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        tool.RUN = Path(self.folder.name)
        lock = patch.object(tool, "LOCK", tool.RUN / "operator.lock")
        lock.start()
        self.addCleanup(lock.stop)
        self.started = []
        self.addCleanup(lambda: [one.kill() or one.wait() for one in self.started])

    def test_the_module_is_not_built_without_its_source(self):
        with patch.object(tool, "__file__", str(tool.RUN / "ninelives")), patch.object(tool.Path, "exists", lambda one: one.name == "build"):
            with self.assertRaisesRegex(tool.Refused, "kernel.tar.gz"):
                tool.hold()

    def test_dkms_builds_the_module_and_the_version_before_goes(self):
        """A stand-in for DKMS keeps what is added in a file, as the real one does in its tree."""
        state, log = tool.RUN / "state", tool.RUN / "log"
        state.write_text("ninelives/0123456789ab, 7.0: installed\n")
        (tool.RUN / "usr/ninelives-0123456789ab").mkdir(parents=True)
        bins = tool.RUN / "bin"
        bins.mkdir()
        (bins / "dkms").write_text(f"""#!/bin/sh
echo "$@" >> {log}
case $1 in
status) cat {state} ;;
add) echo "ninelives/$5: added" >> {state} ;;
remove) sed -i "/$5/d" {state} ;;
esac
""")
        (bins / "dkms").chmod(0o755)
        with patch.dict(os.environ, {"PATH": f"{bins}:{os.environ['PATH']}"}), patch.object(tool, "SOURCES", tool.RUN / "usr"), \
                patch.object(tool, "MODULE", tool.RUN / "by-hand.ko"):
            (tool.RUN / "by-hand.ko").touch()
            source = Path(__file__).resolve().parent.parent / "kernel"
            tool.by_dkms(source)
            [version] = tool.dkms_versions()
            kept = tool.RUN / f"usr/ninelives-{version}"
            self.assertEqual({one.name for one in kept.iterdir()}, {*tool.SOURCE, "dkms.conf"})
            self.assertIn("M=${dkms_tree}/", (kept / "dkms.conf").read_text())
            self.assertFalse((tool.RUN / "usr/ninelives-0123456789ab").exists())
            self.assertFalse((tool.RUN / "by-hand.ko").exists())
            tool.by_dkms(source)
            self.assertEqual(log.read_text().count("add "), 1)

    def test_a_key_that_is_not_enrolled_is_said(self):
        no = subprocess.CompletedProcess([], 1, "", "modprobe: ERROR: could not insert 'ninelives': Key was rejected by service")
        with patch.object(tool, "AT_START", tool.RUN / "start"), patch.object(tool, "HOLDER", tool.RUN / "no-device"), \
                patch.object(tool.subprocess, "run", return_value=no), self.assertRaisesRegex(tool.Refused, "mokutil --import"):
            tool.taken()

    def test_competing_process_and_abrupt_exit(self):
        child = subprocess.Popen([sys.executable, "-c",
            "import fcntl,sys,time; f=open(sys.argv[1],'a'); fcntl.flock(f,2); "
            "print('held',flush=True); time.sleep(30)", str(tool.LOCK)], stdout=subprocess.PIPE)
        try:
            self.assertEqual(child.stdout.readline(), b"held\n")
            with patch.object(tool, "dispatch", return_value=0) as dispatch:
                for command in ("install x", "undo", "renew", "kill a", "renew -- --dry-run"):
                    with self.assertRaisesRegex(tool.Refused, "in progress"):
                        tool.main(command.split())
                dispatch.assert_not_called()
                for command in ("status", "history a", "renew --dry-run --json"):
                    self.assertEqual(tool.main(command.split()), 0)
                self.assertEqual(dispatch.call_count, 3)
        finally:
            child.kill()
            child.wait()
            child.stdout.close()
        with patch.object(tool, "dispatch", return_value=0):
            self.assertEqual(tool.main(["renew"]), 0)

    def test_lock_held_through_dispatch_and_released_on_error(self):
        def competing_install(*args):
            tool.main(["install", "other"])
        with patch.object(tool, "renew", side_effect=competing_install):
            with self.assertRaisesRegex(tool.Refused, "in progress"):
                tool.main(["renew"])
        with patch.object(tool, "renew", return_value=0):
            self.assertEqual(tool.main(["renew"]), 0)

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

    def test_poll_reopens_only_the_selected_journal(self):
        self.say("mch_a")
        self.say("mch_b")
        with patch.object(tool, "keeper", wraps=tool.keeper) as keeper:
            target = tool.machine("mch_a")
            keeper.assert_called_once()
        self.assertNotIn(str(tool.RUN), json.dumps(target))
        self.say("mch_a", life=2)
        with patch.object(Path, "glob", side_effect=AssertionError("fleet scan")):
            updated, = tool.machines("mch_a", journal=target.path)
            self.assertEqual(updated["life"], 2)
            target.path.write_text(json.dumps(self.say("mch_c")))
            self.assertEqual(tool.machines("mch_a", journal=target.path), [])

    def test_a_kill_waits_for_the_next_life(self):
        before = self.say("mch_a1")
        threading.Timer(0.2, lambda: self.say("mch_a1", life=2, deaths=[self.death()], keeper=before["keeper"])).start()
        self.assertIn("life 2", tool.kill(tool.machine("a1")))
        self.assertEqual(self.started[0].wait(5), -signal.SIGKILL)

    def test_wait_for_the_new_keeper_to_take_its_name_without_resignalling(self):
        self.say("mch_a")
        before = tool.machine("a")
        death = dict(self.death(12000, True), pid=before["monitor"])
        after = dict(before, monitor=1729, life=2, deaths=[death], keeper=2026)
        early = dict(after, kept=False, keeper=None)
        with patch.object(tool, "machines", side_effect=[[before], [early], [after]]), \
                patch.object(signal, "pidfd_send_signal") as send:
            self.assertEqual(tool.end(before, signal.SIGUSR2), (after, death))
            send.assert_called_once()

    def test_a_keeper_made_after_the_named_one_is_found(self):
        again = self.started_one("virtax-keeper")  # A child of this process, which stands for the monitor.
        self.say("mch_a1", keeper=self.started_one(), monitor=os.getpid())
        one = tool.machine("a1")
        self.assertEqual((one["keeper"], one["kept"]), (again, True))

    def test_keeper_without_proc_children_requires_a_live_direct_child(self):
        child = self.started_one("virtax-keeper")
        monitor = self.started_one()
        glob = Path.glob
        def restricted(path, pattern):
            return [] if pattern == "*/children" else glob(path, pattern)
        with patch.object(Path, "glob", restricted):
            self.assertIsNone(tool.keeper(dict(keeper=0, monitor=monitor)))
            self.assertEqual(tool.keeper(dict(keeper=0, monitor=os.getpid())), child)
            self.started[0].kill()
            os.waitid(os.P_PID, child, os.WEXITED | os.WNOWAIT)
            self.assertIsNone(tool.keeper(dict(keeper=0, monitor=os.getpid())))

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
        tool.WORKER = folder / "virtax-worker"
        tool.MONITOR.write_text(f"virtax {release}")
        tool.WORKER.write_text(f"worker {release}")
        tool.RECORD.write_text(f"{release}\n{tool.digest(tool.MONITOR)} {tool.MONITOR}\n{tool.digest(tool.WORKER)} {tool.WORKER}\n")

    def build(self, release):
        path = tool.RUN / f"build-{release}"
        path.write_text(f"#!/bin/sh\necho '--orders'\necho 'Nine Lives, for virtax {release}.'\n")
        path.chmod(0o755)
        return path

    def worker(self, release):
        path = tool.RUN / f"worker-{release}"
        path.write_text(f"#!/bin/sh\necho '--vmms'\necho 'Nine Lives, for virtax {release}.'\n")
        path.chmod(0o755)
        return path

    def test_the_guard_asks_again_at_once_after_a_loss_and_later_and_later_after_a_refusal(self):
        class Enough(Exception):
            pass
        clock, asked, cluster = [0], [], {"on": "a", "moving": None}
        members = [dict(kind="ingress", name="i"), dict(kind="worker", name="off", placement="excluded"),
                   *(dict(kind="worker", name=name, placement="included", health="alive") for name in ("a", "b", "stock"))]

        def vx(noun, what, *words):
            if (noun, what) == ("node", "list"):
                return json.dumps({"members": members})
            if what == "list":
                both = [dict(id="mch_1", phase="running", **cluster), dict(id="mch_2", phase="stopped", on="a")]
                return json.dumps({"machines": both})
            to = words[words.index("--to") + 1] if "--to" in words else None
            asked.append((clock[0], words[0], cluster["on"], to))
            return json.dumps({"moving": to or "stock"})

        def sleep(seconds):
            clock[0] += seconds
            if clock[0] == 8:  # It is stood by for, and then its server is lost.
                cluster.update(moving="b")
            if clock[0] == 20:
                cluster.update(on="b", moving=None)
            if clock[0] == 21:
                raise Enough
        with patch.object(tool, "vx", vx), patch.object(tool.time, "sleep", sleep), \
                patch.object(tool.time, "monotonic", lambda: clock[0]), patch("builtins.print"):
            with self.assertRaises(Enough):
                tool.guard()
        # virtax chooses, and where its choice did not stand by the others are asked in turn, then virtax again.
        self.assertEqual(asked, [(0, "mch_1", "a", None), (1, "mch_1", "a", "b"), (3, "mch_1", "a", None),
                                 (7, "mch_1", "a", "b"), (20, "mch_1", "b", None)])

    def test_a_worker_that_stands_by_is_put_in_place_and_undone_with_the_monitor(self):
        self.server("0.1.30")
        with patch.object(tool, "restart") as restart, patch.object(tool, "let_go"), patch("builtins.print"):
            tool.install(self.build("0.1.30"))
            tool.main(["standby", str(self.worker("0.1.30"))])
            self.assertIn("Nine Lives", tool.WORKER.read_text())
            tool.undo()
            self.assertEqual(restart.call_count, 2)
        self.assertEqual(tool.WORKER.read_text(), "worker 0.1.30")
        self.assertEqual(tool.MONITOR.read_text(), "virtax 0.1.30")
        self.assertFalse(tool.own_worker().exists() or tool.OWN.exists())

    def test_a_worker_for_another_release_or_a_monitor_is_not_taken_for_one(self):
        self.server("0.1.30")
        with patch.object(tool, "restart") as restart:
            for file, why in ((self.worker("0.1.23"), "0.1.23.*0.1.30"), (self.build("0.1.30"), "not a virtax-worker")):
                with self.assertRaisesRegex(tool.Refused, why):
                    tool.standby(file)
            restart.assert_not_called()
        self.assertEqual(tool.WORKER.read_text(), "worker 0.1.30")

    def test_undo_puts_back_the_monitor_of_the_release_that_runs(self):
        self.server("0.1.23")
        tool.install(self.build("0.1.23"))
        self.assertIn("Nine Lives", tool.MONITOR.read_text())
        self.server("0.1.30")
        tool.install(self.build("0.1.30"))
        tool.install(self.build("0.1.30"))
        tool.undo()
        self.assertEqual(tool.MONITOR.read_text(), "virtax 0.1.30")
        self.assertFalse(tool.OWN.exists())

    def test_install_loads_the_module_before_the_new_monitor_is_in_place(self):
        self.server("0.1.30")
        with patch.object(tool, "HOLDER", tool.RUN / "no-device"), patch.object(
                tool, "hold", side_effect=lambda: self.assertEqual(tool.MONITOR.read_text(), "virtax 0.1.30") or "loaded") as hold, patch("builtins.print") as said:
            tool.main(["install", str(self.build("0.1.30"))])
            hold.assert_called_once_with()
            self.assertIn("The kernel module: loaded", said.call_args[0][0])
        self.assertIn("Nine Lives", tool.MONITOR.read_text())

    def test_install_goes_on_without_a_module_that_cannot_be_had_and_says_so(self):
        for why in (tool.Refused("no headers"), FileNotFoundError("make"), subprocess.CalledProcessError(1, "depmod")):
            self.server("0.1.30")
            with patch.object(tool, "HOLDER", tool.RUN / "no-device"), patch.object(tool, "hold", side_effect=why), \
                    patch.object(tool, "let_go") as let_go, patch("builtins.print") as said:
                tool.main(["install", str(self.build("0.1.30"))])
                let_go.assert_called_once_with()
                self.assertIn("WITHOUT the kernel module", said.call_args[0][0])
            self.assertIn("Nine Lives", tool.MONITOR.read_text())

    def test_the_module_is_left_out_if_asked_and_not_loaded_twice(self):
        self.server("0.1.30")
        build = str(self.build("0.1.30"))
        with patch.object(tool, "hold") as hold, patch("builtins.print"):
            with patch.object(tool, "HOLDER", tool.RUN / "no-device"):
                tool.main(["install", "--no-module", build])
                tool.main(["install", build, "--anyway", "--no-module"])
            with patch.object(tool, "HOLDER", tool.RUN):  # It is there.
                tool.main(["install", build])
            hold.assert_not_called()

    def test_no_module_is_loaded_for_a_build_that_is_refused(self):
        self.server("0.1.30")
        with patch.object(tool, "hold") as hold:
            with self.assertRaises(tool.Refused):
                tool.main(["install", str(self.build("0.1.23"))])
            for words in (["install"], ["install", "--no-modul", "x"], ["install", "a", "b"]):
                with patch("builtins.print"):
                    self.assertEqual(tool.main(words), 2)
            hold.assert_not_called()

    def test_undo_after_an_upgrade_leaves_the_newer_monitor(self):
        self.server("0.1.23")
        tool.install(self.build("0.1.23"))
        self.server("0.1.30")
        tool.undo()
        self.assertEqual(tool.MONITOR.read_text(), "virtax 0.1.30")
        self.assertFalse(tool.OWN.exists())

    def test_undo_says_so_when_virtax_s_own_monitor_was_not_kept(self):
        self.server("0.1.30")
        tool.MONITOR.write_bytes(self.build("0.1.30").read_bytes())
        with self.assertRaises(tool.Refused):
            tool.undo()

    def test_undo_does_not_put_back_a_monitor_of_another_release(self):
        self.server("0.1.23")
        tool.install(self.build("0.1.23"))
        self.server("0.1.30")
        tool.MONITOR.write_bytes(self.build("0.1.30").read_bytes())  # As a tool that knew no releases left it.
        with self.assertRaises(tool.Refused):
            tool.undo()

    def test_a_build_for_another_release_is_installed_only_if_asked_twice(self):
        self.server("0.1.30")
        with self.assertRaisesRegex(tool.Refused, "0.1.23.*0.1.30"):
            tool.install(self.build("0.1.23"))
        self.assertEqual(tool.MONITOR.read_text(), "virtax 0.1.30")
        tool.install(self.build("0.1.23"), anyway=True)
        self.assertIn("0.1.23", tool.MONITOR.read_text())

    def test_plan_preserves_order_and_never_signals(self):
        self.say("mch_a")
        self.say("mch_b")
        with patch.object(tool, "end") as end, patch("builtins.print") as output:
            tool.main(["renew", "b", "a", "--limit", "1", "--dry-run", "--json"])
            output.assert_called_once_with('["mch_b"]')
            end.assert_not_called()
            with self.assertRaises(tool.Refused):
                tool.renew(["a", "mch_a"])

    def test_rollout_stops_after_budget_breach(self):
        self.server("0.1.30")
        first = self.say("mch_a")
        self.say("mch_b")
        after = dict(tool.machine("a"), life=2)
        death = dict(self.death(20001, True), pid=first["monitor"])
        with patch.object(tool, "end", return_value=(after, death)) as end:
            with self.assertRaisesRegex(tool.Refused, "exceeded"):
                tool.renew(["a", "b", "--max-pause-ms", "20"])
            self.assertEqual(end.call_count, 1)
            death["standstill_us"] = 20000
            self.assertEqual(tool.renew(["--limit", "1", "a", "b", "--max-pause-ms", "20"]), 0)
            self.assertEqual(end.call_count, 2)
            death["renewed"] = False
            with self.assertRaisesRegex(tool.Refused, "unexpected"):
                tool.renew(["a"])

    def test_real_renewal_signal_reaches_only_the_canary(self):
        self.server("0.1.30")
        first = self.say("mch_a")
        self.say("mch_b")
        old = self.started[0]
        second = self.started[2]

        def recover():
            old.wait(5)
            death = dict(self.death(5000, True), pid=first["monitor"])
            self.say("mch_a", life=2, deaths=[death], keeper=first["keeper"])

        thread = threading.Thread(target=recover)
        thread.start()
        try:
            self.assertEqual(tool.main(["renew", "--limit", "1", "a", "b"]), 0)
        finally:
            thread.join()
        self.assertEqual(old.returncode, -signal.SIGUSR2)
        self.assertIsNone(second.poll())

    def test_stale_selection_does_not_signal_old_monitor(self):
        self.say("mch_a")
        old = tool.machine("a")
        self.say("mch_a", life=2)
        with self.assertRaisesRegex(tool.Refused, "changed"):
            tool.kill(old)
        self.assertIsNone(self.started[0].poll())

    def test_batch_checks_keepers_before_first_renewal(self):
        self.say("mch_a")
        self.say("mch_b", keeper=self.started_one())
        with patch.object(tool, "end") as end, self.assertRaisesRegex(tool.Refused, "keeper"):
            tool.renew(["a", "b"])
        end.assert_not_called()

    def test_slow_healthy_guest_stops_fleet_even_with_short_pause(self):
        self.server("0.1.30")
        first = self.say("mch_a")
        self.say("mch_b")
        now = dict(tool.machine("a"), life=2)
        death = dict(self.death(5000, True), pid=first["monitor"])
        second = tool.machine("b")
        args = ["--max-ready-ms", "100", "--max-pause-ms", "10", "a", "b"]
        with patch.object(tool, "end", return_value=(now, death)) as end, \
                patch.object(tool, "guest_check", return_value=b"boot") as probe, \
                patch.object(tool, "machine", side_effect=[dict(now, life=1), second, now] * 2), \
                patch.object(time, "monotonic_ns", side_effect=[0, 20000000, 100000001, 0, 20000000, 100000000]):
            with self.assertRaisesRegex(tool.Refused, "requires"):
                tool.renew(args)
            args.extend(["--guest-check", "/opt/ready"])
            with self.assertRaisesRegex(tool.Refused, "readiness budget"):
                tool.renew(args)
            end.assert_called_once()
            self.assertEqual(probe.call_count, 2)
            self.assertEqual(tool.renew(args + ["--limit", "1"]), 0)

    def test_guest_probe_failure_stops_before_second_machine(self):
        self.server("0.1.30")
        first = self.say("mch_a")
        self.say("mch_b")
        now = dict(tool.machine("a"), life=2)
        death = dict(self.death(5000, True), pid=first["monitor"])
        boot = b"12345678-1234-1234-1234-123456789abc"
        ok = subprocess.CompletedProcess([], 0, boot)
        for results, calls, why in [
            ([subprocess.TimeoutExpired("vx", 20)], 0, "before"),
            ([subprocess.CompletedProcess([], 0, b"")], 0, "before"),
            ([ok, subprocess.CompletedProcess([], 1, boot)], 1, "after"),
            ([ok, subprocess.CompletedProcess([], 0, boot.upper())], 1, "after"),
            ([ok, subprocess.CompletedProcess([], 0, boot.replace(b"a", b"b"))], 1, "boot ID"),
        ]:
            with self.subTest(reason=why), patch.object(tool, "end", return_value=(now, death)) as end, \
                    patch.object(tool.subprocess, "run", side_effect=results) as run:
                with self.assertRaisesRegex(tool.Refused, why):
                    tool.renew(["--guest-check", "/opt/ready", "a", "b"])
                self.assertEqual(end.call_count, calls)
                self.assertEqual(run.call_args_list[0].args[0][:5], ["vx", "machine", "exec", "mch_a", "--"])
                self.assertEqual(run.call_args_list[0].args[0][-2:], ["/opt/ready", "before"])

    def test_probe_runs_inside_guest_and_only_for_live_renewal(self):
        one = self.say("mch_a")
        with patch.object(tool.subprocess, "run") as run:
            tool.renew(["--dry-run", "--guest-check", "/opt/check", "a"])
            with self.assertRaises(tool.Refused):
                tool.renew(["--guest-check", "relative", "a"])
            run.assert_not_called()
        # Execute the guest argv locally to catch quoting and exit-status mistakes.
        real_run = subprocess.run
        def guest(argv, **kwargs):
            return real_run(argv[5:], **kwargs)
        with patch.object(tool.subprocess, "run", side_effect=guest):
            self.assertEqual(tool.guest_check(one, "/bin/true", "before"),
                             Path("/proc/sys/kernel/random/boot_id").read_bytes().strip())
            with self.assertRaises(tool.Refused):
                tool.guest_check(one, "/bin/false", "after")


if __name__ == "__main__":
    unittest.main()
