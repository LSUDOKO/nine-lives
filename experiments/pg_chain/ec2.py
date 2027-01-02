"""Observe externally induced host losses on an existing disposable twin lab.

No permission to terminate instances is needed by this observer. A separate
operator controls failure injection. Fail closed if AWS and Virtax disagree.
"""

import json
import re
import subprocess
import time

from experiments.continuity import require
from prove.lab import vx

NODES = [f"pg{i}" for i in range(1, 6)]


def ssh(node, command):
    require(node in NODES, "unknown lab node")
    return subprocess.check_output(
        ["ssh", "-oBatchMode=yes", "-oConnectTimeout=5", node, command],
        text=True,
        timeout=20,
    ).strip()


def describe(ids):
    result = json.loads(
        subprocess.check_output(
            [
                "aws",
                "ec2",
                "describe-instances",
                "--instance-ids",
                *ids,
                "--output",
                "json",
                "--no-cli-pager",
            ],
            text=True,
            timeout=30,
        )
    )
    found = {
        i["InstanceId"]: (i["State"]["Name"], i.get("PrivateIpAddress"))
        for group in result["Reservations"]
        for i in group["Instances"]
    }
    require(set(found) == set(ids), "incomplete EC2 inventory")
    return found


def inventory():
    table = vx("node", "list")
    ids = {}
    for node in NODES:
        # On Nitro AWS exposes the instance ID as the board serial.
        serial = ssh(node, "sudo -n cat /sys/devices/virtual/dmi/id/board_serial")
        require(re.fullmatch(r"i-[0-9a-f]{17}", serial), "expected Nitro instance ID")
        ids[node] = serial
    require(len(set(ids.values())) == len(NODES), "workers share an instance")
    found = describe(ids.values())
    for node, instance in ids.items():
        state, addr = found[instance]
        require(
            state == "running"
            and addr
            and any(
                row.split()[0:1] == [node] and addr in row.split()
                for row in table.splitlines()
            ),
            "unexpected node address",
        )
    return ids


def boot_ids():
    boots = {node: ssh(node, "cat /proc/sys/kernel/random/boot_id") for node in NODES}
    require(
        len(set(boots.values())) == len(NODES) and all(boots.values()),
        "workers share a kernel",
    )
    return boots


def holder(node):
    # Use the kernel's descriptors, not a guest-reported process number.
    command = """sudo -n python3 - <<'PYTHON'
import json,os,glob
found=[]
for path in glob.glob('/proc/[0-9]*/fd/*'):
    try:
        if 'kvm-vcpu' in os.readlink(path):
            found.append(int(path.split('/')[2]))
    except OSError:
        pass
print(json.dumps(sorted(set(found))))
PYTHON"""
    pids = json.loads(ssh(node, command))
    require(len(pids) == 1, "expected one database VM on dedicated worker")
    return pids


def ready(old, new, started):
    log = ssh(
        old,
        f"sudo -n journalctl -u virtax-worker --since '@{int(started)}' -o cat --no-pager",
    )
    return f"{new} has the machine as it was at its last hold" in log


def observe(node, ids):
    (pid,) = holder(node)
    instance = ids[node]
    require(describe([instance])[instance][0] == "running", "premature failure")
    print("Armed for external failure of", node, instance, flush=True)
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        state = describe([instance])[instance][0]
        if state in ("shutting-down", "terminated"):
            return {"vmm": pid, "instance": instance, "observed_state": state}
        require(state == "running", "expected permanent loss, not stop or reboot")
        time.sleep(1)
    raise TimeoutError("no external failure")


def terminated(node, ids):
    return describe([ids[node]])[ids[node]][0] == "terminated"
