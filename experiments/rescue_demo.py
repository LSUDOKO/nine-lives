"""Only the VM created here is stopped. Test both the CLI and a repeated restore."""

import json
import subprocess
import sys
from pathlib import Path

from experiments.fenced_point import require
from prove.lab import made, vx


def cli(*args, success=True):
    result = subprocess.run(
        [sys.executable, "-m", "experiments.rescue", *args],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    if not success:
        require(
            result.returncode and "source not stopped" in result.stderr, "wrong refusal"
        )
        return None
    require(result.returncode == 0, result.stderr)
    return json.loads(result.stdout)


def run():
    net = made("network", "create", "--name", "lab")
    disk = made(
        "disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", "demo"
    )
    vx("disk", "wait", disk)
    vm = made(
        "machine",
        "create",
        disk,
        "--name",
        "original",
        "--cpus",
        "1",
        "--memory",
        "256M",
        "--net",
        f"eth0={net}",
        "--wait",
        "--",
        "sleep",
        "infinity",
    )

    def boot(machine):
        return vx(
            "machine", "exec", machine, "--", "cat", "/proc/sys/kernel/random/boot_id"
        ).strip()

    before = boot(vm)
    state = cli("capture", "checkpoint", vm)
    args = ["restore", "checkpoint", "--network", net, "--target", state["origin"]]
    cli(*args, success=False)
    vx("machine", "stop", vm, "--force", "--wait")
    restored = cli(*args)
    require(restored == cli(*args), "duplicate restore")
    after = boot(restored["replacement"])
    require(before and before == after, "guest changed")
    Path("rescue.json").write_text(
        json.dumps(
            dict(
                **restored, before=before, after=after, refused_live=True, repeated=True
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    run()
