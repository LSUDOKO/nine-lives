"""Single surviving output authority. A remote shadow has no external I/O."""

import json
import selectors
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

from experiments.duplex import transport
from experiments.fenced_point import require
from prove.lab import vx

WRITER = """
import json,sqlite3,sys
db=sqlite3.connect("file:/tmp/ledger?mode=rw",uri=True)
db.execute("PRAGMA synchronous=FULL")
with db:
    db.execute("CREATE TABLE replies(seq INTEGER PRIMARY KEY, state TEXT)")
print("ready",flush=True)
for frame in sys.stdin:
    i,amount,state=json.loads(frame)
    with db:
        db.execute("BEGIN IMMEDIATE")
        last,total=db.execute("SELECT max(seq),sum(cents) FROM ledger").fetchone()
        if i!=last+1 or state[-2:]!=[i,total+amount]:raise ValueError("wrong transition")
        db.execute("INSERT INTO ledger VALUES(?,2,?)",(i,amount))
        db.execute("INSERT INTO replies VALUES(?,?)",(i,json.dumps(state)))
    print(json.dumps(state),flush=True)
"""
READ = """
import json,sqlite3
db=sqlite3.connect("file:/tmp/ledger?mode=ro",uri=True)
print(json.dumps([db.execute("PRAGMA integrity_check").fetchone()[0],
db.execute("SELECT * FROM ledger ORDER BY seq").fetchall(),
[json.loads(s) for s, in db.execute("SELECT state FROM replies ORDER BY seq")]]))
"""


def amount(i):
    return 17 * i if i <= 10 else (i * 17) % 255 + 1


def validate(state, identity, i, total):
    require(state == identity + [i, total], "bad guest response")


def audit(a, b):
    require(
        a["boot"] != b["boot"]
        and a["witness"] != b["witness"]
        and a["image"] == b["image"]
        and len(b["image"]) == 64,
        "pair",
    )
    require(
        a["killed"]
        and "virtax-vmm" in a["loss"]["processes"]
        and a["loss"]["monitors"],
        "missing failure",
    )
    require(
        a["states"] == b["states"][:6]
        and b["checkpoint"] == a["states"][:5]
        and a["withheld"] == b["states"][6],
        "divergent replay",
    )
    require(
        b["observed"] == a["image"] and 6 <= b["after"] <= len(b["states"]) - 31,
        "no post-loss requests",
    )
    identity = a["states"][0][:3]
    require(
        len(identity[0]) == 36 and len(identity[1]) == 16 and identity[2] == 2,
        "guest identity",
    )
    total = 0
    ledger = []
    for i, state in enumerate(b["states"]):
        total += amount(i)
        validate(state, identity, i, total)
        if i:
            ledger.append([i, 1 if i <= 5 else 2, amount(i)])
    require(b["disk"] == ["ok", ledger, b["states"][6:]], "corrupt ledger")
    ns = b["latency_ns"]
    require(
        len(ns) == len(ledger) - 5 and len(ns) >= 300 and min(ns) > 0, "missing timings"
    )
    return [ns[0] / 1e6, max(ns) / 1e6, sum(t >= 100000000 for t in ns)]


def observe():
    # The postmortem is used only to bound the fault interval in the record.
    transport("send", "ask-6", [6])
    return transport("receive", "ready-7", seconds=120)


def serve(r, vm, q, step):
    cmd = [
        "vx",
        "machine",
        "exec",
        vm,
        "--no-terminal",
        "--input",
        "--",
        "python3",
        "-u",
        "-c",
        WRITER,
    ]
    with (
        subprocess.Popen(
            cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0
        ) as db,
        selectors.DefaultSelector() as sel,
        ThreadPoolExecutor(1) as pool,
    ):
        sel.register(db.stdout, selectors.EVENT_READ)

        def read():
            require(sel.select(timeout=15), "witness timeout")
            return db.stdout.readline().strip()

        try:
            require(read() == b"ready", "no witness")
            identity = r["states"][0][:3]
            total = r["states"][-1][-1]
            r["latency_ns"] = []
            for i in range(6, 1206):
                began = time.monotonic_ns()
                if i == 6:
                    observation = pool.submit(observe)
                    q("cont")
                total += amount(i)
                step(i)
                state = r["states"][-1]
                validate(state, identity, i, total)
                db.stdin.write(json.dumps([i, amount(i), state]).encode() + b"\n")
                require(json.loads(read()) == state, "unconfirmed receipt")
                r["latency_ns"].append(time.monotonic_ns() - began)
                if "after" not in r and observation.done():
                    r.update(after=i, observed=observation.result())
                if i >= 305 and i >= r.get("after", 1206) + 30:
                    break
                time.sleep(0.025)
            require("after" in r, "no postmortem")
        finally:
            db.stdin.close()
            if db.poll() is None:
                db.terminate()
    r["disk"] = json.loads(vx("machine", "exec", vm, "--", "python3", "-c", READ))
