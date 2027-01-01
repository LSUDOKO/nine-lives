"""Observe persistent connections and an append-only Redis stream across four failures."""

import base64
import json
import subprocess
import time
from pathlib import Path

from experiments.payment_loss import interrupt
from prove.lab import address, alive, lives, made, vx


def require(ok):
    if not ok:
        raise RuntimeError("stream continuity violated")


def audit(report):
    rows = report["responses"]
    require(len(rows) == 5 and rows[0][0] and rows[0][1] > 0)
    require(rows == [[*rows[0][:2], f"{i}-0"] for i in range(1, 6)])
    require(
        report["ledger"] == [[f"{i}-0", ["amount", str(i * 17)]] for i in range(1, 6)]
    )
    owners = {}
    require(len(report["events"]) == 4)
    for i, event in enumerate(report["events"]):
        vm = event["machine"]
        require(
            vm == report["machines"][i % 2]
            and event["previous"] == owners.get(vm, event["previous"])
        )
        require(event["monitor"] != event["previous"] and event["pause_us"] > 0)
        owners[vm] = event["monitor"]
        if i < 2:
            require(
                event["exits"] == 2
                and event["members"] == sorted([event["previous"], event["keeper"]])
            )
    require(len(owners) == 2)


def wait(check):
    for _ in range(100):
        if check():
            return
        time.sleep(0.1)
    raise TimeoutError("stream stalled")


def run(r):
    net = made("network", "create", "--name", "streams")

    def create(name, disk, *command):
        vx("disk", "wait", disk)
        return made(
            "machine",
            "create",
            disk,
            "--name",
            name,
            "--memory",
            "256M",
            "--cpus",
            "1",
            "--net",
            f"eth0={net}",
            "--wait",
            "--",
            *command,
        )

    def image(name, tag):
        return made("disk", "from-image", "docker.io/library/" + tag, "--name", name)

    redis = create(
        "orders",
        image("orders", "redis:7-alpine"),
        "redis-server",
        "--appendonly",
        "yes",
        "--appendfsync",
        "always",
        "--dir",
        "/tmp",
        "--protected-mode",
        "no",
    )
    disk = image("proxy", "python:3.13-alpine")
    vx("disk", "wait", disk)
    other = made("disk", "copy", disk, "--name", "client")
    proxy = create("proxy", disk, "sleep", "infinity")
    client = create("client", other, "sleep", "infinity")
    r.update(machines=[redis, proxy, client], events=[])

    def guest(vm, *cmd):
        return vx("machine", "exec", vm, "--", *cmd).strip()

    wheel = base64.b64encode(
        next(Path("out").glob("websockets-*.whl")).read_bytes()
    ).decode()
    for vm in (proxy, client):
        for i in range(0, len(wheel), 32000):
            guest(
                vm,
                "sh",
                "-ec",
                "echo " + wheel[i : i + 32000] + " | base64 -d >> /tmp/ws.zip",
            )

    def start(vm, *args):
        return subprocess.Popen(
            [
                "vx",
                "machine",
                "exec",
                vm,
                "--",
                "python3",
                "-c",
                Path(__file__).with_name("stream_guest.py").read_text(),
                *args,
            ],
            text=True,
            stdout=subprocess.PIPE,
        )

    def ready(vm, marker):
        wait(
            lambda: (
                guest(vm, "sh", "-c", f"if test -f /tmp/{marker}; then echo ok; fi")
                == "ok"
            )
        )

    server = start(proxy, address(redis))
    try:
        ready(proxy, "listening")
        reader = start(client, address(proxy), "client")
        try:
            for i, vm in enumerate([redis, proxy, redis, proxy], 1):
                ready(client, f"ready{i}")
                before = lives(vm)
                event = {"machine": vm, "previous": before["monitor"]}
                r["events"].append(event)
                if i <= 2:
                    interrupt(vm, before, event)
                else:
                    subprocess.run(["./ninelives", "renew", vm], timeout=60, check=True)
                wait(
                    lambda vm=vm, before=before: (
                        lives(vm)["life"] == before["life"] + 1
                        and alive(lives(vm)["monitor"])
                    )
                )
                after = lives(vm)
                event.update(
                    monitor=after["monitor"],
                    pause_us=after["deaths"][-1]["standstill_us"],
                )
                guest(client, "touch", f"/tmp/go{i}")
            output = reader.communicate(timeout=30)[0]
            require(reader.returncode == 0)
            r["responses"] = [json.loads(line) for line in output.splitlines()]
        finally:
            reader.kill()
            reader.wait()
        r["ledger"] = json.loads(
            guest(redis, "redis-cli", "--json", "XRANGE", "orders", "-", "+")
        )
        audit(r)
        r["passed"] = True
    finally:
        server.kill()
        server.wait()


if __name__ == "__main__":
    report = {"passed": False}
    try:
        run(report)
    finally:
        Path("streams.json").write_text(json.dumps(report, indent=2))
