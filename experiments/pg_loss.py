"""Abrupt database VM failure or paired owner recovery. Disposable CI only."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from experiments.continuity import DATA, cluster, eventually, guest, postgres, require
from experiments.payment_loss import interrupt
from prove.lab import alive, lives, vx

CLIENTS, BATCH = 16, 32
COUNT = CLIENTS * BATCH
OPEN = [[i, 1] for i in range(1, CLIENTS + 1)]


def rows(n):
    return [[k, k] for k in range(1, n + 1)]


def writers(command):
    # User-visible output comes only after COMMIT. Each backend also has
    # uncommitted work at the barrier. No client has a reconnect loop.
    script = ["set -e"]
    for writer in range(1, CLIENTS + 1):
        script += [
            f"{command} > /tmp/ack{writer} <<'END' &",
            "SET synchronous_commit='remote_apply';",
        ]
        for i in range(BATCH):
            k = i * CLIENTS + writer
            script += [
                f"BEGIN; SELECT pay({k},{k}) AS decision \\gset",
                f"COMMIT; SELECT {k},{k},pg_backend_pid(),:'decision';",
            ]
        script += [
            f"BEGIN; INSERT INTO messages VALUES ({writer},1);",
            f"UPDATE wallets SET cents=cents-{writer} WHERE id={writer};",
            f"UPDATE wallets SET cents=cents+{writer} WHERE id=-{writer};",
            f"\\! touch /tmp/open{writer}; while [ ! -f /tmp/release ]; do sleep .1; done",
            f"COMMIT; SELECT 'end',{writer},pg_backend_pid();",
            "END",
        ]
    return "\n".join(script + ["wait"])


def audit(r):
    held = r["mode"] == "held"
    require(
        r["mode"] in ("held", "loss")
        and r["sync"] is True
        and len(set(r["machines"])) == len(r["machines"]) == 3,
        "bad topology",
    )
    event = r["failure"]
    require(
        event["exits"] == 2
        and event["keeper"] != r["initial"]
        and event["members"] == sorted([r["initial"], event["keeper"]]),
        "missing paired exit",
    )
    acks = r["acks"]
    require(
        len(acks) == COUNT
        and [row[:2] for row in acks] == rows(COUNT)
        and all(row[3] == "applied" and row[2] > 0 for row in acks),
        "bad acknowledgement",
    )
    sessions = [row[2] for row in acks[:CLIENTS]]
    require(
        len(set(sessions)) == CLIENTS
        and [row[2] for row in acks] == sessions * BATCH
        and r["open"] == sorted(sessions),
        "missing concurrent sessions",
    )
    if held:
        require(
            r["boot_before"]
            and r["boot_after"] == r["boot_before"]
            and r["next"] != r["initial"]
            and r["life"] == 2
            and r["sessions_after"] == sessions,
            "session break",
        )
    else:
        require(
            r["phase"] == "stopped"
            and r["recovery"] == ["t", "f"]
            and r["boot_before"] != r["boot_after"],
            "unfenced promotion",
        )
    wallets = [
        [i, 1000 - (i if held else 0)] for i in range(-CLIENTS, CLIENTS + 1) if i
    ]
    require(
        r["wallets"] == wallets
        and r["after_restart"] == r["ledger"]
        and r["fsync"] == "on"
        and r["integrity"] == "passed",
        "durability failure",
    )
    total = (COUNT + 2) * (COUNT + 3) // 2
    require(
        r["before_retry"] == rows(COUNT + 1)
        and r["messages"] == (OPEN if held else [])
        and r["retry"] == ["duplicate", "conflict", "applied"]
        and r["ledger"] == rows(COUNT + 2)
        and r["balances"] == [1000000 - total, total],
        "ledger discrepancy",
    )


def run(r):
    primary, spare, observer, ip, backup, client, query = cluster(r)
    query(
        ip,
        f"""UPDATE accounts SET cents=1000000 WHERE id=1;
        CREATE TABLE wallets(id int PRIMARY KEY, cents int NOT NULL CHECK(cents>=0));
        INSERT INTO wallets SELECT id, 1000 FROM generate_series(-{CLIENTS},{CLIENTS}) AS id WHERE id<>0""",
    )
    print("synchronous replica ready", flush=True)
    proc = subprocess.Popen(
        ["vx", "machine", "exec", observer, "--", "sh", "-ec", writers(client(ip))]
    )
    try:

        def ready():
            require(proc.poll() is None, "writers exited before barrier")
            return guest(observer, "ls /tmp/open* 2>/dev/null | wc -l") == str(CLIENTS)

        eventually(ready)
        lines = guest(observer, "cat /tmp/ack*").splitlines()
        r["acks"] = sorted(
            [int(k), int(amount), int(pid), status]
            for k, amount, pid, status in (line.split("|") for line in lines)
        )
        require(len(r["acks"]) == COUNT, "incomplete observer")
        r["open"] = json.loads(
            query(
                ip,
                "SELECT json_agg(pid ORDER BY pid) FROM pg_stat_activity WHERE state='idle in transaction'",
            )
        )
        require(len(r["open"]) == CLIENTS, "barrier missing")
        # The injector knows this commit happened, but withholds its response
        # from the application ledger. Reconcile the unknown outcome after loss.
        query(
            ip,
            f"SET synchronous_commit='remote_apply'; SELECT pay({COUNT + 1},{COUNT + 1})",
        )
        r["failure"] = {}
        print("injecting with 16 transactions open", flush=True)
        began = time.monotonic()
        interrupt(primary, lives(primary), r["failure"])
        if r["mode"] == "held":
            eventually(lambda: lives(primary) and lives(primary)["life"] == 2)
            r.update(life=lives(primary)["life"], next=lives(primary)["monitor"])
            guest(observer, "touch /tmp/release")
            require(proc.wait(60) == 0, "client error")
            ends = guest(observer, "cat /tmp/ack* | grep '^end|'").splitlines()
            r["sessions_after"] = [
                pid
                for _, pid in sorted(
                    (int(w), int(p)) for _, w, p in (line.split("|") for line in ends)
                )
            ]
            host, server = ip, primary
        else:
            # Only advance after confirming both pidfds and Virtax's stopped state.
            def stopped():
                r["phase"] = json.loads(vx("machine", "get", primary, "--json"))[
                    "phase"
                ]
                return not alive(r["initial"]) and r["phase"] == "stopped"

            eventually(stopped)
            r["recovery"] = [query(backup, "SELECT pg_is_in_recovery()")]
            postgres(spare, f"pg_ctl -D {DATA} promote -w")
            r["recovery"].append(query(backup, "SELECT pg_is_in_recovery()"))
            host, server = backup, spare
        r["ready_ms"] = round(1000 * (time.monotonic() - began), 2)
        r["boot_after"] = guest(server, "cat /proc/sys/kernel/random/boot_id")
        ledger = (
            "SELECT json_agg(json_build_array(id,amount) ORDER BY id) FROM receipts"
        )
        r["before_retry"] = json.loads(query(host, ledger))
        r["messages"] = json.loads(
            query(
                host,
                "SELECT coalesce(json_agg(json_build_array(writer,seq) ORDER BY writer),'[]') FROM messages",
            )
        )
        k = COUNT + 1
        r["retry"] = query(
            host,
            f"SELECT pay({k},{k}); SELECT pay({k},{k + 1}); SELECT pay({k + 1},{k + 1});",
        ).splitlines()
        r["ledger"] = json.loads(query(host, ledger))
        r["balances"] = json.loads(
            query(host, "SELECT json_agg(cents ORDER BY id) FROM accounts")
        )
        r["fsync"] = query(host, "SHOW fsync")
        # This deliberate restart is after the session and outcome checks.
        postgres(
            server,
            f"pg_ctl -D {DATA} -m fast -w restart -l /tmp/log -o '-c listen_addresses=*'",
        )
        r["after_restart"] = json.loads(query(host, ledger))
        r["wallets"] = json.loads(
            query(
                host,
                "SELECT json_agg(json_build_array(id,cents) ORDER BY id) FROM wallets",
            )
        )
        postgres(server, "pg_amcheck --install-missing --database=postgres")
        r["integrity"] = "passed"
        audit(r)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    require(
        os.environ.get("GITHUB_ACTIONS") == "true" and sys.argv[1] in ("loss", "held"),
        "lab only",
    )
    report = {"mode": sys.argv[1], "passed": False}
    try:
        run(report)
        report["passed"] = True
        print("PASS", report["mode"], report["ready_ms"])
    finally:
        Path("postgres.json").write_text(json.dumps(report))
