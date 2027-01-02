"""Real servers lost one after the other under two machines at once, with the release on them and only `ninelives guard` to see to it.

    python3 -m experiments.lost_server.released make WORKER          on the server with virtax's control, as README.md says
    python3 -m experiments.lost_server.released lose reset panic cut off ...
    python3 -m experiments.lost_server.released cost a b          what standing by costs, before `make`

One machine has 4 processors and 4 GiB, 1.5 GiB of it filled, and keeps accounts for one TCP connection (account.py,
asker.py). The other has PostgreSQL 17, and 16 sessions that each commit one row after the other (pg_chain/traffic.py).
Both connections and sessions are opened once, before the first loss, and never again. `reset` and `off` are sysrq b and
o: nothing is synced and nobody is told. `off` is for good.
"""
import gzip
import json
import secrets
import shlex
import subprocess
import sys
import time
from pathlib import Path

from experiments.pg_chain import quiet, traffic
from prove.lab import address, made, vx

here = Path(__file__).parent
out = Path("released")
SYSRQ = "sudo sh -c 'echo 1 > /proc/sys/kernel/sysrq; %secho %s > /proc/sysrq-trigger'"
CUT = ("sudo systemd-run -q sh -c 'nft \"add table inet cut; add chain inet cut in { type filter hook input priority -500; policy drop; }; "
       "add rule inet cut in tcp dport 22 accept; add chain inet cut out { type filter hook output priority -500; policy drop; }; "
       "add rule inet cut out tcp sport 22 accept; add chain inet cut on { type filter hook forward priority -500; policy drop; }\"; "
       "sleep 20; nft delete table inet cut'")
KILL = {"reset": SYSRQ % ("", "b"), "off": SYSRQ % ("", "o"), "panic": SYSRQ % ("echo 1 > /proc/sys/kernel/panic; ", "c"), "cut": CUT}


def ssh(host, line, check=True, timeout=12):
    done = subprocess.run(["ssh", "-o", "ConnectTimeout=4", "-o", "BatchMode=yes", host, line], text=True, capture_output=True, timeout=timeout)
    if check and done.returncode:
        raise RuntimeError(f"{host}: {line[:60]}: {done.stderr[-300:]}")
    return done.stdout


def until(what, true, most=120, every=0.25):
    began = time.time()
    while time.time() - began < most:
        try:
            if true():
                return round(time.time() - began, 2)
        except (RuntimeError, subprocess.SubprocessError, ValueError, StopIteration):
            pass
        time.sleep(every)
    raise TimeoutError(f"not within {most} s: {what}")


def inside(machine, line):
    return vx("machine", "exec", machine, "--", "sh", "-ec", line)


def make(worker):
    out.mkdir(exist_ok=True)
    net = made("network", "create", "--name", "released")

    def disk(image, name):
        one = made("disk", "from-image", f"docker.io/library/{image}", "--name", name)
        vx("disk", "wait", one)
        return one
    label = ["--on", worker, "--net", f"eth0={net}", "--label", "standby=true"]
    big = made("machine", "create", disk("python:3.13-alpine", "accounts"), "--name", "accounts", "--cpus", "4", "--memory", "4G", *label,
               "--wait", "--", "python3", "-c", (here / "account.py").read_text(), "32")
    inside(big, "dd if=/dev/urandom of=/dev/shm/some bs=1M count=1536 2>/dev/null; sha256sum /dev/shm/some > /dev/shm/sum")
    data = made("disk", "create", "4G", "--name", "rows")
    vx("disk", "wait", data)
    sql = made("machine", "create", disk("postgres:17-alpine", "postgres"), "--name", "postgres", "--cpus", "1", "--memory", "512M", *label,
               "--block", f"data={data}:/data", "--wait", "--", "sleep", "infinity")
    password = secrets.token_hex(24)
    inside(sql, f"""mkdir -p /run/postgresql /data/db; chown postgres /run/postgresql /data/db
su -s /bin/sh postgres -c 'set -e; umask 077; echo {password} > /tmp/pw
initdb -D /data/db --data-checksums --auth-local=trust --auth-host=scram-sha-256 --pwfile=/tmp/pw > /dev/null
echo "host all all all scram-sha-256" >> /data/db/pg_hba.conf
pg_ctl -D /data/db -l /tmp/log -o "-c listen_addresses=* -c shared_buffers=64MB" start -w > /dev/null'""")
    (out / "made.json").write_text(json.dumps(dict(accounts=big, postgres=sql, password=password)))


def cost(new, old):
    """Nobody stands by; a server stands by and each round waits for a clock, as up to 0021; a server stands by as
    released. Each twice, the second time the other way round. The client is on this server, and the machine has one
    processor and 256 MiB, as on 2 January's first measurement."""
    out.mkdir(exist_ok=True)
    clock = "/etc/systemd/system/virtax-worker.service.d/clock.conf"
    ssh(old, f"sudo mkdir -p {Path(clock).parent}; printf '[Service]\\nEnvironment=VIRTAX_STANDBY_QUIET_MS=0\\n' | sudo tee {clock}; sudo systemctl daemon-reload; sudo systemctl restart virtax-worker", timeout=60)
    until("its worker is back", lambda: alive(old))
    net = made("network", "create", "--name", "cost")
    image = made("disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", "cost")
    vx("disk", "wait", image)
    arms = [("nobody stands by", new), ("by the clock, every 40 ms", old), ("as released", new)]
    said = []
    for turn, (arm, on) in enumerate(arms + arms[::-1]):
        own = made("disk", "copy", image, "--name", f"cost-{turn}")
        vx("disk", "wait", own)
        one = made("machine", "create", own, "--name", f"cost-{turn}", "--on", on, "--net", f"eth0={net}", "--cpus", "1", "--memory", "256M",
                   *([] if arm.startswith("nobody") else ["--label", "standby=true"]), "--wait", "--", "python3", "-c", quiet.SERVER)
        since = time.time()
        if not arm.startswith("nobody"):
            vx("machine", "move", one)
            until("it is stood by for", lambda: covered([one], since - 1), 90, 1)
        time.sleep(3)

        def asked(*more):
            return json.loads(subprocess.check_output([sys.executable, "-c", quiet.ASK, address(one), *more], text=True, timeout=60))
        row = {"hashes a second": int(quiet.inside(one, quiet.SPIN)), "synced writes a second": int(quiet.inside(one, quiet.WRITE)), **asked()}
        busy = subprocess.Popen(["vx", "machine", "exec", one, "--", "python3", "-c", quiet.SPIN], text=True, stdout=subprocess.PIPE)
        both = asked("both")["without_a_pause"]
        row["both at once"] = {"hashes a second": int(busy.communicate(timeout=60)[0]), **both}
        said.append(dict(arm=arm, on=on, **row))
        print(json.dumps(said[-1]), flush=True)
        (out / "cost.json").write_text(json.dumps(said, indent=1))
        vx("machine", "stop", one, "--force", "--wait")
    ssh(old, f"sudo rm {clock}; sudo systemctl daemon-reload; sudo systemctl restart virtax-worker", timeout=60)
    until("its worker is back", lambda: alive(old))
    return 0


def listed():
    return {one["id"]: one for one in json.loads(vx("machine", "list", "--label", "standby=true", "--json"))["machines"]}


def alive(server):
    return any(one["name"] == server and one.get("health") == "alive" for one in json.loads(vx("node", "list", "--json"))["members"])


def covered(ids, since):
    """Each machine runs, is moving, and the server it runs on has said that the other one has it."""
    now = listed()
    for one in ids:
        on = now[one]["on"]
        if now[one]["phase"] != "running" or not now[one].get("moving"):
            return False
        log = ssh(on, f"sudo journalctl -u virtax-worker --since '@{since:.0f}' --no-pager -o cat")
        if not any(one in line and "has the machine as it was at its last hold" in line for line in log.splitlines()):
            return False
    return True


def processes(server):
    return int(ssh(server, "pgrep -xc virtax-vmm || true").strip() or 0)


def lose(kinds):
    had = json.loads((out / "made.json").read_text())
    ids = [had["accounts"], had["postgres"]]
    at = {one: address(one) for one in ids}
    before = {one: inside(one, "cat /proc/sys/kernel/random/boot_id").strip() for one in ids}
    sql = f"PGPASSWORD={had['password']} psql -XAtq -v ON_ERROR_STOP=1 -U postgres -h {at[ids[1]]} -d postgres"

    def query(statement):
        return subprocess.check_output(f"{sql} -c {shlex.quote(statement)}", shell=True, text=True, timeout=60).strip()
    query(traffic.SCHEMA)
    subprocess.run("rm -f /tmp/load-stop /tmp/stream-*", shell=True, check=True)
    guard = subprocess.Popen([sys.executable, "-u", "ninelives", "guard"], stdout=open(out / "guard.log", "w"), stderr=subprocess.STDOUT)
    rows = subprocess.Popen(["sh", "-ec", traffic.script(sql)])
    accounts = subprocess.Popen([sys.executable, str(here / "asker.py"), at[ids[0]], "7000", "86400", str(out / "asked.json")],
                                stdout=subprocess.DEVNULL, stderr=open(out / "asked.err", "w"))

    def said():
        live = json.loads((out / "asked.json.live").read_text())
        return live["count"], [int(subprocess.check_output(["wc", "-l", f"/tmp/stream-{w}"]).split()[0]) for w in range(1, traffic.WRITERS + 1)]
    turns, since = [], time.time()
    try:
        for kind in kinds:
            turn = dict(kind=kind, covered_after_s=until("both machines are stood by for", lambda: covered(ids, since - 1), 180, 1))
            time.sleep(5)
            now = listed()
            turn["on"] = {name: now[had[name]]["on"] for name in ("accounts", "postgres")}
            lost = turn["lost"] = turn["on"]["accounts"]
            turn["boot"] = ssh(lost, "cat /proc/sys/kernel/random/boot_id").strip()
            turn["asked"], turn["rows"] = said()
            turn["at"], since = time.strftime("%FT%TZ", time.gmtime()), time.time()
            try:
                ssh(lost, KILL[kind], check=False, timeout=4)
            except subprocess.TimeoutExpired:
                pass
            hit = [one for one in ids if now[one]["on"] == lost]
            turn["taken_after_s"] = until("another server has them", lambda: all((new := listed()[one])["on"] != lost and new["phase"] == "running" for one in hit), 60)
            turn["now"] = {name: listed()[had[name]]["on"] for name in ("accounts", "postgres")}
            until("both are answered again", lambda: said()[0] > turn["asked"] + 20 and all(b > a + 2 for a, b in zip(turn["rows"], said()[1])), 60)
            turn["resumed"] = said()
            if kind != "off":
                time.sleep(25 if kind == "cut" else 5)
                turn["back_after_s"] = until("the lost server is back", lambda: ssh(lost, "systemctl is-active virtax-worker", check=False).strip() == "active" and alive(lost), 240, 2)
                turn["same_boot"] = ssh(lost, "cat /proc/sys/kernel/random/boot_id").strip() == turn["boot"]
                until("it has let both go", lambda: processes(lost) <= 2 or all(listed()[one]["on"] != lost for one in ids), 60, 1)
            turns.append(turn)
            (out / "turns.json").write_text(json.dumps(turns, indent=1))
            print(json.dumps({key: turn.get(key) for key in ("kind", "lost", "now", "covered_after_s", "taken_after_s", "back_after_s")}), flush=True)
        time.sleep(5)
    finally:
        # The client ends by itself once its time is over: it is told so by its signal.
        Path("/tmp/load-stop").touch()
        guard.terminate()
        final = said()
        accounts.terminate()
        try:
            rows.wait(240)  # each session still has what its pipe holds to commit
        except subprocess.TimeoutExpired:
            rows.kill()
    live = json.loads((out / "asked.json.live").read_text())
    # A new connection asks for the accounts: what the machine has in its memory, and on its disk with the cache dropped.
    end = json.loads(subprocess.run([sys.executable, "-c", f"import socket; one = socket.create_connection(('{at[ids[0]]}', 7000), 10); one.sendall(b'all\\n'); print(one.makefile().readline())"],
                                    text=True, capture_output=True, check=True).stdout)
    for left in (2, 1, 0):  # `vx machine exec` does not outlive a switch of servers: the machine is asked again
        try:
            disk = json.loads(vx("machine", "exec", ids[0], "--", "python3", "-c", (here / "verify.py").read_text()).strip().splitlines()[-1])
            break
        except subprocess.CalledProcessError:
            if not left:
                raise
            print("the check of the disk is asked for again", flush=True)
            time.sleep(5)
    report = dict(turns=[], receipts=[], final=final)
    with gzip.open(out / "receipts.tsv.gz", "wt") as archive:
        for w in range(1, traffic.WRITERS + 1):
            lines = Path(f"/tmp/stream-{w}").read_text().splitlines()
            archive.writelines(f"{w}\t{line}\n" for line in lines)
            _, pid, port, token = lines[0].split("|")
            assert all(line == f"{n}|{pid}|{port}|{token}" for n, line in enumerate(lines, 1)), "a receipt is missing or a session changed"
            report["receipts"].append([w, len(lines), int(pid), int(port), token])
    # Started anew, so that what is counted was on the disk.
    inside(ids[1], "su -s /bin/sh postgres -c 'set -e; pg_ctl -D /data/db -l /tmp/log -m immediate restart -w > /dev/null'")
    report["ledger"] = json.loads(query(traffic.LEDGER))
    report["total"] = int(query("SELECT count(*) FROM traffic"))
    checks = {
        "every server lost had both machines or one, and another had them after": all(turn["lost"] not in turn["now"].values() for turn in turns),
        "every loss was a loss": all(turn.get("same_boot", False) == (turn["kind"] == "cut") for turn in turns),
        "accounts: one TCP connection, every answer the next number": live["wrong"] == 0 and live["error"] is None and live["count"] <= end["count"] <= live["count"] + 5000,
        "accounts: every line on the disk, by the chain of hashes": disk["bad"] == 0 and disk["sqlite"] == "ok" and disk["lines"] >= live["count"],
        "accounts: 1.5 GiB of its memory as it was written": "OK" in inside(ids[0], "sha256sum -c /dev/shm/sum"),
        "the same boots": all(inside(one, "cat /proc/sys/kernel/random/boot_id").strip() == before[one] for one in ids),
        "postgres: 16 sessions held, each commit that a client saw is there, and nothing else": rows.returncode == 0 and report["ledger"] == report["receipts"] and report["total"] == sum(row[1] for row in report["receipts"]),
    }
    result = dict(turns=turns, checks=checks, answers=live["count"], slowest_s=max([gap["seconds"] for gap in live["gaps"]], default=None), commits=report["total"],
                  gaps=live["gaps"], disk=disk, receipts=report["receipts"], ledger=report["ledger"], guard=(out / "guard.log").read_text().splitlines())
    (out / "released.json").write_text(json.dumps(result, indent=1))
    for what, so in checks.items():
        print("ok  " if so else "FAIL", what)
    print(f"{len(turns)} losses, {result['answers']} answers, {result['commits']} commits")
    return 0 if turns and all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit({"make": make, "cost": cost}[sys.argv[1]](*sys.argv[2:]) if sys.argv[1] != "lose" else lose(sys.argv[2:]))
