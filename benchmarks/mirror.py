"""Compare two hot read replicas against each individual stream on exactly the same requests."""

import json
import subprocess
import tempfile
import time
from pathlib import Path

from benchmarks.roundtrip import scheduled
from experiments.fenced_point import require
from prove.lab import address, lives, made, vx, working

HERE = Path(__file__).parent
COUNT = 60


def audit(r):
    rows = r["rows"]
    require(
        len(rows) == COUNT and len(set(r["machines"])) == 3, "missing guests or trials"
    )
    prev = r["start"]
    seq = 1
    identity = rows[0]["identity"]
    require(
        len(identity) == 2
        and identity[0][0] != identity[1][0]
        and identity[0][1] != identity[1][1]
        and all(len(w) == 3 and all(w) and w[2] == 32768 for w in identity),
        "wrong guests",
    )
    stats = {"interrupted": [], "peer": [], "first": []}
    for i, row in enumerate(rows):
        slot = i % 2
        require(
            row["slot"] == slot
            and row["action"] == action(i)
            and row["life"] == 2 + i // 2
            and row["pause_us"] > 0,
            "wrong fault",
        )
        require(
            len(row["progress"]) == len(prev) == 6
            and all(0 < a < b for a, b in zip(prev, row["progress"])),
            "workload stalled",
        )
        prev = row["progress"]
        seq += len(row["sent"])
        require(
            row["last"] == seq
            and row["identity"] == identity
            and row["period_ns"] == 20000000,
            "session or schedule changed",
        )
        a, b = row["replies"]
        require(
            len(row["winners"]) == len(a)
            and all(
                i in (0, 1) and row["replies"][i][n] == min(a[n], b[n])
                for n, i in enumerate(row["winners"])
            ),
            "incorrect first response",
        )
        require(len(a) == len(b) == len(row["sent"]), "missing answer")
        for name, stamps in zip(
            stats,
            [row["replies"][slot], row["replies"][1 - slot], list(map(min, a, b))],
        ):
            samples = [[s, t - s] for s, t in zip(row["sent"], stamps)]
            stats[name].extend(scheduled(dict(row, samples=samples))[0])
    return {
        k: [len(v), sum(x >= 100000000 for x in v), max(v) / 1e6]
        for k, v in stats.items()
    }


def action(i):
    return ("kill", "renew", "renew", "kill")[i % 4]


def run(r):
    net = made("network", "create", "--name", "mirror")
    disk = made(
        "disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", "one"
    )
    vx("disk", "wait", disk)
    disks = [disk]
    for name in ("two", "client"):
        disks.append(made("disk", "copy", disk, "--name", name))
        vx("disk", "wait", disks[-1])
    with tempfile.TemporaryDirectory() as td:
        source = Path(td) / "service.py"
        source.write_text(
            (HERE / "pressure.py").read_text()
            + "\nIMMEDIATE_REPLIES=True\n"
            + (HERE / "roundtrip_guest.py").read_text()
        )
        servers = [
            working("mirror" + str(i), d, net, cpus=4, memory="256M", program=source)
            for i, d in enumerate(disks[:2])
        ]
    observer = made(
        "machine",
        "create",
        disks[2],
        "--name",
        "observer",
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

    def progress():
        return [
            x
            for vm in servers
            for x in json.loads(vx("machine", "exec", vm, "--", "cat", "/tmp/progress"))
        ]

    time.sleep(2)
    r.update(machines=servers + [observer], start=progress(), rows=[])
    cmd = [
        "vx",
        "machine",
        "exec",
        observer,
        "--",
        "python3",
        "-c",
        (HERE / "mirror_client.py").read_text(),
        *map(address, servers),
        str(COUNT),
    ]
    client = subprocess.Popen(cmd, text=True, stdout=subprocess.PIPE)
    try:
        for i in range(COUNT):
            require(json.loads(client.stdout.readline()) == ["ready", i], "bad window")
            vm = servers[i % 2]
            before = lives(vm)
            subprocess.run(["./ninelives", action(i), vm], timeout=40, check=True)
            vx("machine", "exec", observer, "--", "touch", f"/tmp/recovered-{i}")
            row = json.loads(client.stdout.readline())
            after = lives(vm)
            death = after["deaths"][-1]
            require(
                death["pid"] == before["monitor"]
                and not death["failed"]
                and not death["refused"]
                and death["renewed"] == (action(i) == "renew"),
                "wrong handoff",
            )
            row.update(
                slot=i % 2,
                action=action(i),
                life=after["life"],
                pause_us=death["standstill_us"],
                progress=progress(),
            )
            r["rows"].append(row)
            Path("mirror.json").write_text(json.dumps(r))
        require(client.wait(timeout=30) == 0, "client failed")
    finally:
        client.kill()
        client.wait()
    print(audit(r))


if __name__ == "__main__":
    run({})
