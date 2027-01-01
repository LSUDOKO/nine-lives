"""Kill a Virtax monitor and keeper together at SQLite payment boundaries."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from prove.guest.ledger import CASES, RETRIES, require
from prove.lab import alive, keepers, lives, pair, vx
from prove.replay import transfers


def interrupt(machine, before, event):
    """Pin both processes, isolate them and observe both exits before proceeding."""
    monitor, keeper = before["monitor"], before["keeper"]
    with ExitStack() as stack:
        fds = []
        for pid in (monitor, keeper):
            fd = os.pidfd_open(pid)
            stack.callback(os.close, fd)
            fds.append(fd)
        require(lives(machine)["monitor"] == monitor and list(keepers(monitor)) == [keeper]
                and Path(f"/proc/{monitor}/exe").samefile("/usr/local/bin/virtax-vmm"),
                "unexpected machine owner")
        group = Path("/sys/fs/cgroup") / f"nine-payment-{os.getpid()}-{monitor}"
        group.mkdir()
        members = group / "cgroup.procs"
        for pid in (monitor, keeper):
            members.write_text(str(pid))
        actual = sorted(map(int, members.read_text().split()))
        require(actual == sorted([monitor, keeper]) and not select.select(fds, [], [], 0)[0],
                "membership changed before injection")
        event.update(keeper=keeper, members=actual)
        (group / "cgroup.kill").write_text("1")
        for fd in fds:
            require(select.select([fd], [], [], 5)[0], "missing pidfd exit")
        event["exits"] = 2
        group.rmdir()


def verify(report):
    """Recompute balances and require an unbroken chain of monitor ownership."""
    require(transfers(report) == 901, "missing final payment")
    previous = report["events"][0]["monitor"]
    require(type(previous) is int and previous > 0, "invalid initial monitor")
    for event in report["events"][1:] + report["retry_events"]:
        require(event["previous"] == previous and event["monitor"] != previous,
                "wrong predecessor")
        if event["action"] == "kill":
            keeper = event["keeper"]
            require(type(keeper) is int and keeper > 0 and keeper not in (previous, event["monitor"])
                    and event["members"] == sorted([previous, keeper]) and event["exits"] == 2,
                    "missing paired loss")
        previous = event["monitor"]


def handoff(server, event, held, build):
    before = lives(server)
    pid = before["monitor"]
    action = event["action"]
    if action == "control":
        event.update(life=before["life"], monitor=pid)
        return
    event["previous"] = pid
    if action == "kill":
        interrupt(server, before, event)
    else:
        subprocess.run([ROOT / "ninelives", "install", build], check=True, timeout=30)
        subprocess.run([ROOT / "ninelives", "renew", server], check=True, timeout=30)
    until = time.monotonic() + 20
    while time.monotonic() < until:
        after = lives(server)
        if after and after["life"] > before["life"] and alive(after["monitor"]):
            break
        if not held and json.loads(vx("machine", "get", server, "--json"))["phase"] == "stopped":
            event["stopped"] = True
            return
        time.sleep(.02 if held else .3)
    else:
        raise RuntimeError("neither recovery nor confirmed stop")
    death = after["deaths"][-1]
    require(held and after["life"] == before["life"] + 1 and death["pid"] == pid
            and death["renewed"] == (action == "renew") and not death["failed"]
            and not death.get("refused") and Path(f"/proc/{after['monitor']}/exe").samefile("/usr/local/bin/virtax-vmm"),
            "unexpected takeover")
    event.update(life=after["life"], monitor=after["monitor"], standstill_us=death["standstill_us"])


def run(held, report):
    program = ROOT / "prove/guest/ledger.py"
    original = ROOT / "out/virtax-vmm"
    new = ROOT / "out/virtax-vmm.new"
    require(original.read_bytes() != new.read_bytes(), "need two builds")
    require(Path("/dev/ninelives").exists() == held, "wrong kernel configuration")
    server, _, observer, address, _ = pair(f"loss-{os.getpid()}", program=program)
    report.update(server=server, observer=observer, events=[], retry_events=[])
    with subprocess.Popen(["vx", "machine", "exec", observer, "--", "python3", "-c",
                           program.read_text(), address], text=True, stdout=subprocess.PIPE) as client:
        timer = threading.Timer(300, client.kill)
        timer.start()
        try:
            for n, (action, phase) in enumerate(CASES + RETRIES, 1):
                require(json.loads(client.stdout.readline()) == [n, action, phase], "wrong boundary")
                event = dict(number=n, action=action, phase=phase)
                report["events" if n <= len(CASES) else "retry_events"].append(event)
                build = original if n in (6, 10) else new
                handoff(server, event, held, build)
                print(event, flush=True)
                if event.get("stopped"):
                    require(not held and n == 2 and event["exits"] == 2, "unexpected stop")
                    report["expected_loss"] = True
                    return
                vx("machine", "exec", observer, "--", "touch", f"/tmp/release-{n}")
            report["result"] = json.loads(client.stdout.readline())
            require(client.wait(20) == 0, "observer failed")
            verify(dict(report, passed=True))
            report["passed"] = True
        finally:
            timer.cancel()
            if client.poll() is None:
                client.kill()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("held", "control"))
    args = parser.parse_args()
    record = dict(mode=args.mode, passed=False)
    try:
        run(args.mode == "held", record)
    finally:
        Path("payment-loss.json").write_text(json.dumps(record, indent=2))
