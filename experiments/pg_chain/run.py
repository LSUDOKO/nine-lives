"""Real twin worker/VM failure, keeping one psql process per connection."""

import json
import os
import re
import secrets
import shlex
import subprocess
import time
from pathlib import Path

from experiments.continuity import guest, postgres, require
from experiments.pg_chain import encoding, traffic
from prove.lab import address, holders, made, vx

DATA = "/data/db"
CLIENTS, LOSSES = 16, 3
REPORT = Path("chain.json")
SCHEMA = """
CREATE TABLE wallets(id int PRIMARY KEY, balance int NOT NULL CHECK(balance>=0));
INSERT INTO wallets SELECT n,10000 FROM generate_series(-16,16) n WHERE n<>0;
CREATE TABLE payments(w int,n int,amount int,xid bigint, PRIMARY KEY(w,n));
"""


def script(command):
    # A complete psql script, not a loop that reconnects. The TEMP row has
    # no persistent copy. Connection replacement would lose it.
    lines = [
        "CREATE TEMP TABLE sentinel AS SELECT md5(random()::text) AS token;",
        "SELECT 'start',:w,pg_backend_pid(),inet_client_port(),token FROM sentinel;",
    ]
    for n in range(1, LOSSES + 1):
        lines += [
            f"INSERT INTO payments VALUES(:w,{-n},0,txid_current());",
            f"SELECT 'ack',:w,{-n},pg_backend_pid(),inet_client_port(),token FROM sentinel;",
            "BEGIN;",
            f"UPDATE wallets SET balance=balance-(:w+{n}) WHERE id=:w;",
            f"UPDATE wallets SET balance=balance+(:w+{n}) WHERE id=-:w;",
            f"INSERT INTO payments VALUES(:w,{n},:w+{n},txid_current());",
            f"SELECT 'open',:w,{n},pg_backend_pid(),inet_client_port(),token,txid_current() FROM sentinel;",
            f"\\! touch /tmp/open{n}-$w; while [ ! -f /tmp/release{n} ]; do sleep .05; done",
            f"SELECT 'live',:w,{n},pg_backend_pid(),inet_client_port(),token,txid_current() FROM sentinel;",
            "COMMIT;",
            f"SELECT 'ack',:w,{n},pg_backend_pid(),inet_client_port(),token FROM sentinel;",
            f"\\! touch /tmp/done{n}-$w",
        ]
    return f"""set -e
for w in $(seq 1 {CLIENTS}); do
  export w
  {command} -v w="$w" > /tmp/evidence-$w <<'SQL' &
{chr(10).join(lines)}
SQL
done
wait"""


def wait_for(condition, label, seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return
        time.sleep(0.3)
    raise TimeoutError(label)


def group(node):
    require(node in [f"pg{i}" for i in range(1, LOSSES + 2)], "outside lab")
    return Path("/sys/fs/cgroup/system.slice") / f"pg-lab-{node}.service"


def members(node):
    try:
        return set(map(int, (group(node) / "cgroup.procs").read_text().split()))
    except FileNotFoundError:
        return set()


def lost(node):
    return not members(node) and not Path("/run/netns", node).exists()


def refused(node):
    """TCP segments that a server threw away for a wrong checksum."""
    lines = subprocess.check_output(
        ["ip", "netns", "exec", node, "cat", "/proc/net/snmp"], text=True
    ).splitlines()
    names, values = [line.split() for line in lines if line.startswith("Tcp:")]
    return int(values[names.index("InCsumErrors")])


def cut(node):
    require(
        os.environ.get("GITHUB_ACTIONS") == "true"
        and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
        "disposable only",
    )
    pids = members(node)
    vms = pids & holders()
    names = sorted(Path(f"/proc/{pid}/comm").read_text().strip() for pid in pids)
    require(len(vms) == 1 and names.count("virtax-worker") >= 2, "wrong worker")
    require(
        all(
            os.stat(f"/proc/{pid}/ns/net").st_ino
            == os.stat(f"/run/netns/{node}").st_ino
            for pid in pids
        ),
        "shared namespace",
    )
    (group(node) / "cgroup.kill").write_text("1")
    wait_for(lambda: not members(node), "source exit", 8)
    subprocess.run(["ip", "netns", "delete", node], check=True)
    require(lost(node), "source still present")
    return {"vmm": vms.pop(), "processes": names, "removed": True}


def observed(machine):
    status = vx("machine", "get", machine)
    return re.search(r"Worker: (\S+)", status)[1], re.search(r"Phase: (\S+)", status)[
        1
    ].lower()


def provision(r, disk=None):
    net = made("network", "create", "--name", "chain")
    disk = disk or Path("/run/pg-chain/disk").read_text().strip()
    peer = made("disk", "copy", disk, "--name", "observer")
    vx("disk", "wait", peer)

    def boot(disk, node, *args):
        return made(
            "machine",
            "create",
            disk,
            "--name",
            node,
            "--on",
            node,
            "--cpus",
            "1",
            "--memory",
            "512M",
            "--net",
            f"eth0={net}",
            *args,
            "--wait",
            "--",
            "sleep",
            "infinity",
        )

    data = made("disk", "create", "2G", "--name", "pg-data")
    vx("disk", "wait", data)
    r["data_disk"] = data
    machine = boot(
        disk, "pg1", "--block", f"data={data}:/data", "--label", "standby=true"
    )
    r["mount"] = guest(machine, "grep ' /data ' /proc/mounts")
    require(
        r["mount"].split()[2] in ("ext4", "xfs", "btrfs"),
        "database needs a disk filesystem",
    )
    observer = boot(peer, "pg5")
    ip = address(machine)
    password = secrets.token_hex(24)
    print(f"::add-mask::{password}", flush=True)
    r.update(
        machine=machine,
        observer=observer,
        address=ip,
        boot=guest(machine, "cat /proc/sys/kernel/random/boot_id"),
    )
    guest(
        machine,
        "mkdir -p /run/postgresql /data/db; chown postgres /run/postgresql /data/db",
    )
    postgres(
        machine,
        f"""umask 077
echo {password} >/tmp/pw
initdb -D {DATA} --data-checksums --auth-local=trust --auth-host=scram-sha-256 --pwfile=/tmp/pw >/dev/null
echo 'host all all {address(observer)}/32 scram-sha-256' >>{DATA}/pg_hba.conf
pg_ctl -D {DATA} -l /tmp/log -o "-c listen_addresses=* -c shared_buffers=32MB" start -w
psql -Xq -v ON_ERROR_STOP=1 <<'SQL'
{SCHEMA}
SQL""",
    )
    cmd = f"PGPASSWORD={password} psql -XAtq -v ON_ERROR_STOP=1 -U postgres -h {ip} -d postgres"
    return machine, observer, cmd


def run(r, cloud=None, loaded=False):
    disk = None
    if not cloud and Path("out/trial").exists():
        r["profile"] = Path("out/profile").read_text().strip()
        require(
            r["profile"] in ("gigabit", "unlimited", "corrupt"), "unknown link profile"
        )
        r["trial"] = int(Path("out/trial").read_text())
        r["host_boot"] = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        r["cpu"] = next(
            line.split(":", 1)[1].strip()
            for line in Path("/proc/cpuinfo").read_text().splitlines()
            if line.startswith("model name")
        )
    if cloud:
        r["instances"] = cloud.inventory()
        r["host_boot_ids"] = cloud.boot_ids()
        disk = made(
            "disk",
            "from-image",
            "docker.io/library/postgres:17-alpine",
            "--name",
            "chain",
        )
        vx("disk", "wait", disk)
    machine, observer, cmd = provision(r, disk)

    def query(statement):
        return guest(observer, cmd + " -c " + shlex.quote(statement))

    def barrier(marker):
        wait_for(
            lambda: (
                guest(observer, f"ls /tmp/{marker}-* 2>/dev/null|wc -l") == str(CLIENTS)
            ),
            marker,
        )

    def notes():
        return [
            line.split("|")
            for line in guest(observer, "cat /tmp/evidence-*").splitlines()
        ]

    print("client probe", query("select version()"), flush=True)
    load = None
    if loaded:
        r["load_writers"] = traffic.WRITERS
        query(traffic.SCHEMA)
        load = traffic.start(observer, cmd)
    proc = subprocess.Popen(
        ["vx", "machine", "exec", observer, "--", "sh", "-ec", script(cmd)]
    )
    try:
        for n in range(1, LOSSES + 1):
            old, new = f"pg{n}", f"pg{n + 1}"
            barrier(f"open{n}")
            r["client"] = notes()
            require(observed(machine) == (old, "running"), "wrong active owner")
            event = {"old": old, "new": new}
            r["turns"].append(event)
            print("standing by", event, flush=True)
            started = time.time()
            vx("machine", "move", machine, "--to", new)

            def ready(old=old, new=new, started=started, event=event):
                if cloud:
                    return cloud.ready(old, new, started)
                log = subprocess.check_output(
                    ["journalctl", "-u", f"pg-lab-{old}", "--no-pager", "-o", "cat"],
                    text=True,
                )
                if "trial" in r and "standby encoding selected" in log:
                    plain = re.sub(r"\x1b\[[0-9;]*m", "", log)
                    match = re.search(
                        r"standby encoding selected.*?compressed=(true|false)", plain
                    )
                    if not match:
                        match = re.search(
                            r"compressed=(true|false).*?standby encoding selected",
                            plain,
                        )
                    require(match is not None, "missing pacing confirmation")
                    event["compressed"] = match[1] == "true"
                return f"{new} has the machine as it was at its last hold" in log

            wait_for(ready, "no confirmed standby", 90)
            if "trial" in r:
                require(
                    event.get("compressed") is ((r["trial"] + n) % 2 == 0),
                    "wrong encoding",
                )
            if loaded:
                if "trial" in r:
                    event["resources"] = [encoding.counters((old, new))]
                traffic.progress(observer, event)
                if "trial" in r:
                    event["resources"].append(encoding.counters((old, new)))
                    if r["profile"] == "gigabit":
                        event["shaper"] = encoding.shaper(new)
            event["sessions"] = json.loads(
                query(
                    "SELECT json_agg(pid ORDER BY pid) FROM pg_stat_activity WHERE state='idle in transaction'"
                )
            )
            require(len(event["sessions"]) == CLIENTS, "missing open work")
            time.sleep(0.2 + secrets.randbelow(800) / 1000)
            began = time.monotonic()
            if cloud:
                event.update(cloud.observe(old, r["instances"]))
                # The external controller cannot timestamp the loss exactly.
                began = time.monotonic()
            else:
                if r.get("profile") == "corrupt":
                    event["refused"] = {node: refused(node) for node in (old, new)}
                    require(
                        all(event["refused"].values()), "no damaged packet arrived"
                    )
                event.update(cut(old))
            guest(observer, f"touch /tmp/release{n}")
            barrier(f"done{n}")
            event["elapsed_ms"] = round((time.monotonic() - began) * 1000, 2)
            r["client"] = notes()
            wait_for(
                lambda new=new: observed(machine) == (new, "running"), "no takeover"
            )
            event["boot"] = guest(machine, "cat /proc/sys/kernel/random/boot_id")
            event["address"] = address(machine)
            if cloud:
                event["active"] = cloud.holder(new)
                wait_for(
                    lambda old=old: cloud.terminated(old, r["instances"]),
                    "termination",
                    180,
                )
                event["removed"] = True
            else:
                event["active"] = sorted(members(new) & holders())
            if loaded:
                event["resumed"] = traffic.counts(observer)

                def moving(event=event):
                    event["after"] = traffic.counts(observer)
                    return all(b > a for a, b in zip(event["resumed"], event["after"]))

                wait_for(moving, "traffic stalled")
            print("survived", event, flush=True)
        require(proc.wait(timeout=30) == 0, "clients failed")
        if loaded:
            traffic.finish(observer, load, r)
        r["removed"] = [
            cloud.terminated(t["old"], r["instances"]) if cloud else lost(t["old"])
            for t in r["turns"]
        ]
        if cloud:
            final = cloud.describe(r["instances"].values())
            r["final_states"] = {
                node: final[instance][0] for node, instance in r["instances"].items()
            }
        postgres(
            machine,
            f"pg_amcheck --install-missing --all --heapallindexed; pg_ctl -D {DATA} -m fast -w stop; pg_checksums --check -D {DATA}; pg_ctl -D {DATA} -l /tmp/log -o '-c listen_addresses=* -c shared_buffers=32MB' start -w",
        )
        if loaded:
            r["ledger"] = json.loads(query(traffic.LEDGER))
            r["total"] = int(query("SELECT count(*) FROM traffic"))
        r["mount_after"] = guest(machine, "grep ' /data ' /proc/mounts")
        require(r["mount_after"] == r["mount"], "changed data mount")
        r["clean"] = True
        r["payments"] = json.loads(
            query(
                "SELECT json_agg(json_build_array(w,n,amount,xid) ORDER BY w,n) FROM payments"
            )
        )
        r["wallets"] = json.loads(
            query(
                "SELECT json_agg(json_build_array(id,balance) ORDER BY id) FROM wallets"
            )
        )
    finally:
        if load and load.poll() is None:
            load.kill()
            load.wait()
        if proc.poll() is None:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    import argparse

    from experiments.pg_chain.verify import audit

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--observe-ec2",
        action="store_true",
        help="use existing pg1..pg5 and wait for independent failure injection",
    )
    parser.add_argument(
        "--loaded", action="store_true", help="add 16 continuous SQL writers"
    )
    args = parser.parse_args()
    cloud = None
    if args.observe_ec2:
        from experiments.pg_chain import ec2 as cloud
    result = {
        "turns": [],
        "passed": False,
        "environment": "ec2" if cloud else "namespaces",
    }
    try:
        run(result, cloud, args.loaded)
        audit(result)
        result["passed"] = True
    finally:
        REPORT.write_text(json.dumps(result, indent=2))
