"""Three servers lost under one running machine, one after the other, and nobody asks for the next one to stand by.

    sudo -E python3 -m experiments.pg_chain.guarded      on a hosted runner, after IMAGE=python:3.13-alpine experiments/pg_chain/nodes

`ninelives guard` runs beside it and is told of nothing. The workers are isolated nodes of one runner:
processes, network, storage directory and monitor of each are their own, the kernel and the pool are shared.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

from experiments.pg_chain.run import cut, members, observed, wait_for
from prove.lab import address, find, here, holders, made, vx

LOSSES = 3
NODES = [f"pg{n}" for n in range(1, LOSSES + 2)]


def machine(name, disk, net, node, *shape):
    return made("machine", "create", disk, "--name", name, "--on", node, "--cpus", "1", "--memory", "256M",
                "--net", f"eth0={net}", *shape)


def stands_by(node, since):
    """The worker that stands by has the machine as it was: the one it runs on says so."""
    log = subprocess.check_output(["journalctl", "-u", f"pg-lab-{node}", f"--since=@{since:.0f}", "--no-pager", "-o", "cat"], text=True)
    return "has the machine as it was at its last hold" in log


def main():
    net = made("network", "create", "--name", "guarded")
    disk = Path("/run/pg-chain/disk").read_text().strip()  # Made before the nodes joined: they have no name server.
    other = made("disk", "copy", disk, "--name", "guarded-asks")
    vx("disk", "wait", other)
    works = machine("guarded", disk, net, "pg1", "--label", "standby=true", "--wait", "--", "python3", "-c", (here / "guest/server.py").read_text())
    asks = machine("guarded-asks", other, net, "pg5", "--wait", "--", "sleep", "infinity")
    # No machine is to be placed on the client's server, or on the runner's first worker, which is virtax's own.
    for node in set(find(json.loads(vx("node", "list", "--json")), "name")) - set(NODES):
        print("left out:", node, subprocess.run(["vx", "node", "exclude", node], capture_output=True, text=True).stderr.strip(), flush=True)
    began = time.time()
    guard = subprocess.Popen([sys.executable, "ninelives", "guard"], stdout=open("guard.log", "w"), stderr=subprocess.STDOUT)
    vx("machine", "exec", asks, "--", "python3", "-c",
       "import subprocess, sys; open('/var/tmp/client.py', 'w').write(sys.argv[1]);"
       "subprocess.Popen(['python3', '/var/tmp/client.py', sys.argv[2], '86400'], stdin=subprocess.DEVNULL,"
       " stdout=open('/var/tmp/said', 'w'), stderr=subprocess.STDOUT, start_new_session=True)",
       (here / "guest/client.py").read_text(), address(works))
    turns = []
    try:
        for _ in range(LOSSES):
            on, _phase = observed(works)
            wait_for(lambda on=on: stands_by(on, began), f"nobody stood by for {on}", 120)
            covered = time.time()
            time.sleep(4)  # Answers that come while it is stood by for.
            lost = time.monotonic()
            turn = {"lost": on, "stood_by_after_s": round(covered - began, 1), **cut(on)}
            wait_for(lambda on=on: observed(works)[0] != on and observed(works)[1] == "running", "nobody took over", 60)
            turn["taken_after_s"] = round(time.monotonic() - lost, 1)
            turn["now"] = observed(works)[0]
            turn["holders"] = len(members(turn["now"]) & holders())
            began = time.time()
            turns.append(turn)
            print(json.dumps(turn), flush=True)
        time.sleep(3)
        vx("machine", "exec", asks, "--", "touch", "/tmp/enough")
        said = {}

        def done():
            lines = [line for line in vx("machine", "exec", asks, "--", "cat", "/var/tmp/said").splitlines() if '"asked"' in line]
            said.update(json.loads(lines[-1]) if lines else {})
            return said
        wait_for(done, "the client says nothing", 180)
    finally:
        guard.terminate()
        guard.wait()
        print(Path("guard.log").read_text())
    after, before = said.get("after") or {}, said.get("before") or {}
    checks = {
        "three servers were lost, each a different one": len({turn["lost"] for turn in turns}) == LOSSES,
        "each time one other server had the machine": all(turn["holders"] == 1 and turn["now"] != turn["lost"] for turn in turns),
        "the one TCP connection held, no answer lost, repeated or out of order": said.get("asked", 0) > 1 and after.get("answered") == said["asked"] + 1 and not said["broken"],
        "the same boot": bool(after) and after.get("boot") == before.get("boot"),
        "the count in its memory is right": said.get("counted") is True,
        "every block of its disk read back as written": bool(after) and after["wrong"] == 0 and not after["errors"] and after["writes"] > before["writes"],
    }
    result = dict(at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), turns=turns, checks=checks, asked=said.get("asked"), broken=said.get("broken"),
                  slowest_ms=max((took for _, took in said.get("slow") or []), default=None), disk={key: after.get(key) for key in ("writes", "reads", "wrong", "errors")},
                  guard=Path("guard.log").read_text().splitlines())
    Path("guarded.json").write_text(json.dumps(result, indent=1))
    for what, so in checks.items():
        print("ok  " if so else "FAIL", what)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
