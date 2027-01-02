"""Two independent Virtax installations. Application-level mirrored payments.

No PG protocol or WAL on the artifact relay. Its only inputs are fixed, checked
integer request/receipt batches and observations of the disposable source.
"""

import json
import os
import secrets
import subprocess
import sys
from pathlib import Path

from experiments.continuity import DATA, SCHEMA, eventually, guest, postgres, require
from experiments.duplex import cut, transport
from prove.lab import made, vx

CLIENTS = 16
ROUNDS = 8
BOOT = Path("/proc/sys/kernel/random/boot_id")


def batch(n):
    return [[k, k % 17 + 1] for k in range((n - 1) * CLIENTS + 1, n * CLIENTS + 1)]


def ledger(n):
    return [row for i in range(1, n + 1) for row in batch(i)]


def fence():
    require(
        os.environ.get("ROLE") == "source"
        and os.geteuid() == 0
        and os.environ.get("GITHUB_ACTIONS") == "true",
        "disposable source only",
    )
    # Do not let service restart policies recreate the old writer.
    units = [
        "virtax-" + name + ".service"
        for name in ("worker", "storage", "control", "ingress")
    ]
    for unit in units:
        directory = Path("/run/systemd/system") / (unit + ".d")
        directory.mkdir(exist_ok=True)
        (directory / "zz-pg-lab.conf").write_text("[Service]\nRestart=no\n")
    subprocess.run(["systemctl", "daemon-reload"], check=True)
    for unit in units:
        require(
            subprocess.check_output(
                ["systemctl", "show", "--value", "-p", "Restart", unit], text=True
            ).strip()
            == "no",
            "restart still enabled",
        )
    before = {}
    for unit in units:
        pid = int(
            subprocess.check_output(
                ["systemctl", "show", "--value", "-p", "MainPID", unit]
            )
        )
        require(pid > 1, "missing service before cut")
        group = Path("/sys/fs/cgroup/system.slice") / unit / "cgroup.procs"
        require(
            str(pid) in group.read_text().split(), "service not in the captured group"
        )
        before[unit] = pid
    cut()
    for unit in units:
        require(
            subprocess.check_output(
                ["systemctl", "show", "--value", "-p", "MainPID", unit], text=True
            ).strip()
            == "0",
            "service still running",
        )

    record = Path("loss.json")
    record.write_text(
        json.dumps(dict(json.loads(record.read_text()), services=before, stopped=units))
    )


def setup(r):
    disk = made(
        "disk", "from-image", "docker.io/library/postgres:17-alpine", "--name", "ledger"
    )
    vx("disk", "wait", disk)
    vm = made(
        "machine",
        "create",
        disk,
        "--name",
        "ledger",
        "--cpus",
        "2",
        "--memory",
        "512M",
        "--wait",
        "--",
        "sleep",
        "infinity",
    )
    r["machine"] = vm
    r["guest_boot"] = guest(vm, "cat /proc/sys/kernel/random/boot_id")
    guest(vm, "mkdir -p /run/postgresql; chown postgres /run/postgresql")
    postgres(
        vm,
        f"""initdb -D {DATA} --auth-local=trust --auth-host=reject >/dev/null
pg_ctl -D {DATA} -l /tmp/log start -w
psql -Xq -v ON_ERROR_STOP=1 <<'SQL'
{SCHEMA}
SQL""",
    )
    return vm


def sql(vm, query):
    return postgres(vm, "psql -XAtq -v ON_ERROR_STOP=1 <<'SQL'\n" + query + "\nSQL")


def writers(vm):
    # One psql backend per writer, with a barrier inside each transaction.
    commands = ["set -e"]
    for i in range(CLIENTS):
        commands.append(f"psql -XAtq -v ON_ERROR_STOP=1 > /tmp/result{i} <<'SQL' &")
        for n in range(1, ROUNDS + 1):
            k, cents = batch(n)[i]
            commands.extend(
                [
                    f"BEGIN; INSERT INTO messages VALUES ({i},{n});",
                    f"\\! touch /tmp/open{n}-{i}; while [ ! -f /tmp/go{n} ]; do sleep .1; done",
                    f"SELECT pay({k},{cents}) AS decision \\gset",
                    f"COMMIT; SELECT {k},{cents},pg_backend_pid(),:'decision';",
                    f"\\! touch /tmp/done{n}-{i}",
                ]
            )
        commands.append("SQL")
    commands.append("wait")
    import shlex

    return subprocess.Popen(
        [
            "vx",
            "machine",
            "exec",
            vm,
            "--",
            "sh",
            "-ec",
            "su postgres -s /bin/sh -c " + shlex.quote("\n".join(commands)),
        ]
    )


def barrier(vm, key):
    eventually(
        lambda: guest(vm, f"ls /tmp/{key}-* 2>/dev/null | wc -l") == str(CLIENTS)
    )


def commit(vm, n, r):
    barrier(vm, f"open{n}")
    guest(vm, f"touch /tmp/go{n}")
    barrier(vm, f"done{n}")
    raw = guest(vm, "cat /tmp/result*")
    results = sorted(
        [int(k), int(v), int(pid), status]
        for k, v, pid, status in (line.split("|") for line in raw.splitlines())
    )
    require(
        [row[:2] for row in results] == ledger(n)
        and all(row[3] == "applied" for row in results),
        "bad commit",
    )
    r["commits"] = results
    return [row[:2] for row in results[-CLIENTS:]]


def identity(r):
    return [r[k] for k in ("boot", "machine", "guest_boot")]


def source(vm, r):
    fail_at = 4 + secrets.randbelow(3)
    transport("send", "ready-0", identity(r))
    for n in range(1, fail_at + 1):
        require(
            transport("receive", f"ask-{n}", seconds=420) == batch(n), "invalid request"
        )
        committed = commit(vm, n, r)
        if n == fail_at:
            # The last response never leaves the primary. The next 16
            # transactions are still open, with no payment submitted yet.
            barrier(vm, f"open{n + 1}")
            r["open"] = json.loads(
                sql(
                    vm,
                    "SELECT json_agg(pid ORDER BY pid) FROM pg_stat_activity WHERE state='idle in transaction'",
                )
            )
            require(len(r["open"]) == CLIENTS, "not all clients in flight")
            subprocess.run(
                [
                    "sudo",
                    "--preserve-env=GITHUB_ACTIONS,ROLE",
                    "python3",
                    "-m",
                    "experiments.pg_pair",
                    "cut",
                ],
                check=True,
            )
            r["loss"] = json.loads(Path("loss.json").read_text())
            transport("send", f"reply-{n}", ["fenced", identity(r), r["loss"]])
            return
        transport("send", f"reply-{n}", ["committed", committed])


def check_loss(loss):
    # Both units run virtax-worker. The storage process has the storage
    # subcommand, so /proc/PID/comm alone cannot distinguish their roles.
    units = {
        "virtax-" + name + ".service"
        for name in ("worker", "storage", "control", "ingress")
    }
    require(
        loss["monitors"]
        and "virtax-vmm" in loss["processes"]
        and loss["processes"].count("virtax-worker") >= 2
        and set(loss["services"]) == set(loss["stopped"]) == units
        and len(set(loss["services"].values())) == 4
        and min(loss["services"].values()) > 1,
        "missing process loss",
    )


def destination(vm, r):
    upstream = transport("receive", "ready-0", seconds=480)
    require(
        len(upstream) == 3 and all(a != b for a, b in zip(upstream, identity(r))),
        "same host",
    )
    r.update(upstream=upstream, acks=[], epochs=[])
    epoch = 1
    for n in range(1, ROUNDS + 1):
        if epoch == 1:
            transport("send", f"ask-{n}", batch(n))
            reply = transport("receive", f"reply-{n}")
            if reply[0] == "fenced":
                require(reply[1] == upstream, "wrong owner")
                check_loss(reply[2])
                r["fence"] = reply[2]
                epoch = 2
            else:
                require(reply == ["committed", batch(n)], "unverified commit")
        # No application acknowledgement before this durable copy commits.
        receipts = commit(vm, n, r)
        with Path("ack.jsonl").open("a") as out:
            print(json.dumps([epoch, receipts]), file=out, flush=True)
            os.fsync(out.fileno())
        r["epochs"].append(epoch)
        r["acks"].extend(receipts)
    require(epoch == 2, "no takeover")
    k, cents = batch(r["epochs"].index(2) + 1)[0]
    r["retry"] = sql(
        vm, f"SELECT pay({k},{cents}); SELECT pay({k},{cents + 1});"
    ).splitlines()
    postgres(vm, f"pg_ctl -D {DATA} -m fast -w restart -l /tmp/log")
    r["ledger"] = json.loads(
        sql(
            vm, "SELECT json_agg(json_build_array(id,amount) ORDER BY id) FROM receipts"
        )
    )
    r["balances"] = json.loads(
        sql(vm, "SELECT json_agg(cents ORDER BY id) FROM accounts")
    )


def audit(a, b, observed):
    require(
        a["passed"]
        and b["passed"]
        and b["upstream"] == identity(a)
        and all(x and y and x != y for x, y in zip(identity(a), identity(b))),
        "identity",
    )
    check_loss(a["loss"])
    require(a["loss"] == b["fence"], "unconfirmed loss")
    n = len(a["commits"]) // CLIENTS
    require(
        n in (4, 5, 6) and b["epochs"] == [1] * (n - 1) + [2] * (ROUNDS - n + 1),
        "wrong transition",
    )
    for report, rounds in ((a, n), (b, ROUNDS)):
        rows = report["commits"]
        sessions = [x[2] for x in rows[:CLIENTS]]
        require(
            [x[:2] for x in rows] == ledger(rounds)
            and len(set(sessions)) == CLIENTS
            and min(sessions) > 0
            and [x[2] for x in rows] == sessions * rounds
            and all(x[3] == "applied" for x in rows),
            "backend or commit changed",
        )
    require(
        a["open"] == sorted(row[2] for row in a["commits"][:CLIENTS]),
        "missing open transactions",
    )
    total = sum(v for _, v in ledger(ROUNDS))
    require(
        observed == [[epoch, batch(i)] for i, epoch in enumerate(b["epochs"], 1)]
        and b["acks"] == b["ledger"] == ledger(ROUNDS)
        and b["balances"] == [10000 - total, total]
        and b["retry"] == ["duplicate", "conflict"],
        "receipt mismatch",
    )
    return n


if __name__ == "__main__":
    if sys.argv[1:] == ["cut"]:
        fence()
    elif sys.argv[1:] == ["audit"]:
        print(
            "First uncertain batch",
            audit(
                json.loads(Path("source.json").read_text()),
                json.loads(Path("destination.json").read_text()),
                [
                    json.loads(line)
                    for line in Path("ack.jsonl").read_text().splitlines()
                ],
            ),
        )
    else:
        role = os.environ["ROLE"]
        r = {"boot": BOOT.read_text().strip(), "passed": False}
        proc = None
        try:
            machine = setup(r)
            proc = writers(machine)
            {"source": source, "destination": destination}[role](machine, r)
            r["passed"] = True
        finally:
            Path(role + ".json").write_text(json.dumps(r))
            if proc and proc.poll() is None:
                proc.kill()
                proc.wait()
