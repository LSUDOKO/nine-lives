"""Disposable Virtax/KVM lab. Three guests, synchronous WAL and an external witness."""

import json
import secrets
import shlex
import subprocess
import time
from contextlib import ExitStack
from pathlib import Path

from experiments.payment_loss import interrupt
from prove.lab import address, alive, lives, made, vx

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "ninelives"
OLD, NEW = ROOT / "out/old", ROOT / "out/new"
STEPS = ("upgrade", "paired", "reject", "rollback", "upgrade")
DATA = "/tmp/db"
SCHEMA = """
CREATE TABLE messages(writer int, seq int, PRIMARY KEY(writer,seq));
CREATE TABLE accounts(id int primary key, cents int NOT NULL CHECK(cents>=0));
INSERT INTO accounts VALUES (1,10000),(2,0);
CREATE TABLE receipts(id int PRIMARY KEY, amount int NOT NULL);
CREATE FUNCTION pay(k int, amount_in int) RETURNS text LANGUAGE plpgsql AS $$
BEGIN
 INSERT INTO receipts VALUES (k,amount_in) ON CONFLICT DO NOTHING;
 IF NOT FOUND THEN
   IF (SELECT amount FROM receipts WHERE id=k) <> amount_in THEN RETURN 'conflict'; END IF;
   RETURN 'duplicate';
 END IF;
 UPDATE accounts SET cents=cents-amount_in WHERE id=1;
 UPDATE accounts SET cents=cents+amount_in WHERE id=2;
 RETURN 'applied';
END $$;
"""


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def guest(vm, script):
    return vx("machine", "exec", vm, "--", "sh", "-ec", script).strip()


def postgres(vm, command):
    return guest(vm, "su postgres -s /bin/sh -c " + shlex.quote("set -e; " + command))


def tool(*args):
    subprocess.run([TOOL, *args], timeout=90, check=True)


def eventually(check):
    for _ in range(150):
        if check():
            return
        time.sleep(0.1)
    raise TimeoutError("condition never became true")


def handoff(vm, action, event):
    before = lives(vm)
    pid = before["monitor"]
    event.update(action=action, previous=pid, life=before["life"])
    target = OLD if action == "rollback" else NEW
    if action == "paired":
        interrupt(vm, before, event)
    elif action == "reject":
        broken = ROOT / "out/reject"
        broken.write_text(
            '#!/bin/sh\nif [ "$1" = --help ]; then echo --orders; exit 0; fi\nkill -KILL $$\n'
        )
        broken.chmod(0o755)
        tool("install", "--anyway", broken)
        try:
            result = subprocess.run([TOOL, "renew", vm], timeout=60, check=False)
            require(result.returncode == 1, "broken build accepted")
            eventually(lambda: lives(vm)["life"] > before["life"])
            require(lives(vm)["deaths"][-1]["failed"] > 0, "failure not recorded")
        finally:
            tool("install", target)
    else:
        tool("install", "--anyway", target)
        tool("renew", vm)
    eventually(
        lambda: lives(vm)["life"] > before["life"] and alive(lives(vm)["monitor"])
    )
    after = lives(vm)
    death = after["deaths"][-1]
    require(
        death["pid"] == pid and after["life"] == before["life"] + 1, "wrong transition"
    )
    require(
        Path(f"/proc/{after['monitor']}/exe").read_bytes() == target.read_bytes(),
        "wrong build",
    )
    event.update(
        monitor=after["monitor"],
        pause_us=death["standstill_us"],
        build=target.name,
        failed=death["failed"],
    )


def audit(r):
    require(
        r.get("passed") is True and r["backend"].isdigit() and r["boot_before"],
        "no guest proof",
    )
    expected = [[writer, i] for writer in (1, 2) for i in range(1, 6)]
    require(
        r["concurrent"] == expected and r["messages"] == expected,
        "lost concurrent write",
    )
    require(
        len(r["sessions"]) == 2
        and len(set(r["sessions"] + [r["backend"]])) == 3
        and all(
            pid.isdigit() and int(pid) > 0 for pid in r["sessions"] + [r["backend"]]
        ),
        "wrong sessions",
    )

    require(
        len(r["machines"]) == 3
        and len(set(r["machines"])) == 3
        and len(r["events"]) == len(STEPS),
        "missing guest or step",
    )
    previous = r["initial"]
    for i, (action, event) in enumerate(zip(STEPS, r["events"]), 1):
        require(
            event["action"] == action
            and event["life"] == i
            and event["previous"] == previous
            and event["monitor"] != previous
            and event["pause_us"] > 0
            and event["build"] == ("old" if action == "rollback" else "new")
            and (event["failed"] > 0) == (action == "reject"),
            "invalid takeover",
        )
        if action == "paired":
            require(
                event["exits"] == 2
                and event["keeper"] != previous
                and event["members"] == sorted([previous, event["keeper"]]),
                "missing paired exit",
            )
        previous = event["monitor"]
    require(
        r["acks"] == [[i, i * 17] for i in range(1, 6)],
        "missing client acknowledgement",
    )
    require(
        r["fenced"] is True
        and r["sync"] is True
        and r["boot_before"] == r["boot_after"],
        "unsafe transition",
    )
    require(r["retry"] == ["duplicate", "conflict", "applied"], "retry mismatch")
    require(
        r["balances"] == [9643, 357] and r["ledger"] == r["acks"] + [[6, 102]],
        "ledger mismatch",
    )


def cluster(r):
    network = made("network", "create", "--name", "bank")
    disk = made(
        "disk", "from-image", "docker.io/library/postgres:17-alpine", "--name", "bank"
    )
    vx("disk", "wait", disk)
    disks = [disk] + [
        made("disk", "copy", disk, "--name", name) for name in ("spare", "observer")
    ]
    r["machines"] = [
        made(
            "machine",
            "create",
            d,
            "--name",
            name,
            "--cpus",
            "1",
            "--memory",
            "512M",
            "--net",
            f"eth0={network}",
            "--wait",
            "--",
            "sleep",
            "infinity",
        )
        for d, name in zip(disks, ("primary", "spare", "observer"))
    ]
    primary, spare, observer = r["machines"]
    ip, backup = address(primary), address(spare)
    password = secrets.token_hex(24)
    print(f"::add-mask::{password}", flush=True)
    r.update(
        initial=lives(primary)["monitor"],
        events=[],
        boot_before=guest(primary, "cat /proc/sys/kernel/random/boot_id"),
    )
    for vm in [primary, spare]:
        guest(vm, "mkdir -p /run/postgresql; chown postgres /run/postgresql")
    postgres(
        primary,
        f"""umask 077
echo {password} >/tmp/pw
initdb -D {DATA} --auth-local=trust --auth-host=scram-sha-256 --pwfile=/tmp/pw >/dev/null
echo 'host all all 0.0.0.0/0 scram-sha-256' >>{DATA}/pg_hba.conf
echo 'host replication postgres {backup}/32 scram-sha-256' >>{DATA}/pg_hba.conf
pg_ctl -D {DATA} -l /tmp/log -o "-c listen_addresses=*" start -w""",
    )

    def client(host):
        return f"PGPASSWORD={password} psql -XAtq -v ON_ERROR_STOP=1 -U postgres -h {host} -d postgres"

    def query(host, statement):
        return guest(observer, client(host) + " -c " + shlex.quote(statement))

    query(ip, SCHEMA)
    postgres(
        spare,
        f"""PGPASSWORD={password} pg_basebackup -d 'host={ip} user=postgres application_name=spare' -D {DATA} -R -X stream
pg_ctl -D {DATA} -l /tmp/log -o "-c listen_addresses=*" start -w""",
    )
    query(ip, "ALTER SYSTEM SET synchronous_standby_names='spare'")
    query(ip, "SELECT pg_reload_conf()")
    eventually(
        lambda: (
            query(
                ip,
                "SELECT count(*) FROM pg_stat_replication WHERE application_name='spare' AND sync_state='sync'",
            )
            == "1"
        )
    )
    r["sync"] = True
    return primary, spare, observer, ip, backup, client, query


def run(r):
    primary, spare, observer, ip, backup, client, query = cluster(r)
    # Keep the same backend and a real open transaction through each handoff.
    sql = ["SET synchronous_commit='remote_apply';"]
    for i in range(1, 6):
        sql.extend(
            [
                "BEGIN;",
                f"SELECT pay({i},{17 * i});",
                f"\\! touch /tmp/open{i}; while [ ! -f /tmp/go{i} ]; do sleep .1; done",
                "COMMIT;",
                f"SELECT 'ack,{i},{17 * i},'||pg_backend_pid();",
            ]
        )
    with ExitStack() as stack:

        def session(commands):
            process = subprocess.Popen(
                [
                    "vx",
                    "machine",
                    "exec",
                    observer,
                    "--",
                    "sh",
                    "-ec",
                    client(ip) + " <<'SQL'\n" + "\n".join(commands) + "\nSQL",
                ],
                stdout=subprocess.PIPE,
                text=True,
            )
            stack.enter_context(process)
            stack.callback(process.kill)
            return process

        proc = session(sql)
        writers = []
        for w in (1, 2):
            commands = ["SET synchronous_commit='remote_apply';"]
            for i in range(1, 6):
                commands.extend(
                    [
                        "BEGIN;",
                        f"INSERT INTO messages VALUES ({w},{i});",
                        f"\\! touch /tmp/w{w}-{i}; while [ ! -f /tmp/go{i} ]; do sleep .1; done",
                        "COMMIT;",
                        f"SELECT '{w},{i},'||pg_backend_pid();",
                    ]
                )
            writers.append(session(commands))
        for i, action in enumerate(STEPS, 1):
            eventually(
                lambda i=i: guest(
                    observer,
                    f"if test -f /tmp/open{i} && test -f /tmp/w1-{i} && test -f /tmp/w2-{i}; then echo yes; fi",
                )
            )
            event = {}
            r["events"].append(event)
            handoff(primary, action, event)
            print(event, flush=True)
            guest(observer, f"touch /tmp/go{i}")
        output, _ = proc.communicate(timeout=60)
        require(proc.returncode == 0, "client failed")
        r.update(sessions=[], concurrent=[])
        for writer in writers:
            results = writer.communicate(timeout=60)[0].splitlines()
            rows = [line.split(",") for line in results]
            require(
                writer.returncode == 0
                and len(rows) == 5
                and len({row[2] for row in rows}) == 1,
                "writer failed",
            )
            r["sessions"].append(rows[0][2])
            r["concurrent"].extend([int(w), int(n)] for w, n, _ in rows)
    lines = output.splitlines()
    require(lines[::2] == ["applied"] * 5, "missing debit")
    acks = [s.split(",") for s in lines[1::2]]
    require(
        len({a[3] for a in acks}) == 1 and all(a[0] == "ack" for a in acks),
        "session changed",
    )
    r.update(
        acks=[[int(a[1]), int(a[2])] for a in acks],
        backend=acks[0][3],
        boot_after=guest(primary, "cat /proc/sys/kernel/random/boot_id"),
    )
    require(
        query(backup, "SELECT pg_is_in_recovery(), count(*) FROM receipts") == "t|5",
        "standby lag",
    )
    pid = lives(primary)["monitor"]
    vx("machine", "stop", primary, "--force", "--wait")
    require(
        not alive(pid)
        and json.loads(vx("machine", "get", primary, "--json"))["phase"] == "stopped",
        "unsafe promotion",
    )
    r["fenced"] = True
    postgres(spare, f"pg_ctl -D {DATA} promote -w")
    r["retry"] = query(
        backup, "SELECT pay(5,85); SELECT pay(5,86); SELECT pay(6,102);"
    ).splitlines()
    r["ledger"] = json.loads(
        query(
            backup,
            "SELECT json_agg(json_build_array(id,amount) ORDER BY id) FROM receipts",
        )
    )
    r["balances"] = json.loads(
        query(backup, "SELECT json_agg(cents ORDER BY id) FROM accounts")
    )
    r["messages"] = json.loads(
        query(
            backup,
            "SELECT json_agg(json_build_array(writer,seq) ORDER BY writer,seq) FROM messages",
        )
    )
    audit(dict(r, passed=True))


if __name__ == "__main__":
    report = {"passed": False}
    try:
        run(report)
        report["passed"] = True
    finally:
        Path("bank.json").write_text(json.dumps(report, indent=2))
