"""Unthrottled SQL clients in the observer guest, separate from held transfers."""

import subprocess
import time

from experiments.continuity import guest, require

WRITERS = 16
SCHEMA = """
CREATE TABLE traffic(
 w int, n int, backend int, port int, token text, payload text,
 PRIMARY KEY(w,n)
);
"""
# One statement per autocommit. Each receipt comes from a unique ledger row.
# A new connection would lose the TEMP table. Stop feeding SQL and drain the
# pipes before comparing the final receipts against the restarted database.
SQL = """
CREATE TEMP TABLE identity_row AS SELECT md5(random()::text) AS token;
"""
WRITE = """INSERT INTO traffic SELECT :w,%s,pg_backend_pid(),inet_client_port(),token,repeat(token,32) FROM identity_row RETURNING n,backend,port,token;"""
LEDGER = """
SELECT json_agg(json_build_array(w, count, backend, port, token) ORDER BY w)
FROM (
 SELECT w,count(*) AS count,backend,port,token FROM traffic
 GROUP BY w,backend,port,token
 HAVING min(n)=1 AND max(n)=count(*) AND bool_and(payload=repeat(token,32))
) s
"""
# Also check the table total to catch extra invalid groups hidden by HAVING.


def script(cmd):
    return f"""set -eu
pids=""
for w in $(seq 1 {WRITERS}); do
  (
    echo '{SQL.strip()}'
    i=1
    while [ ! -e /tmp/load-stop ]; do
      printf '{WRITE}\\n' "$i"
      i=$((i+1))
    done
  ) | {cmd} -v w="$w" > /tmp/stream-$w &
  pids="$pids $!"
done
for p in $pids; do wait "$p"; done
"""


def counts(observer):
    raw = guest(
        observer,
        f"""for i in $(seq 1 {WRITERS}); do
        wc -l < /tmp/stream-$i || echo 0
    done""",
    )
    values = list(map(int, raw.split()))
    require(len(values) == WRITERS, "incomplete traffic sample")
    return values


def progress(observer, event):
    first = counts(observer)
    start = time.monotonic()
    time.sleep(5)
    last = counts(observer)
    event.update(before=first, armed=last, sample_s=round(time.monotonic() - start, 3))
    require(all(b > a for a, b in zip(first, last)), "stalled before fault")
    print("observed load", event, flush=True)


def finish(observer, proc, report):
    guest(observer, "touch /tmp/load-stop")
    require(proc.wait(timeout=120) == 0, "traffic client error")
    report["receipts"] = []
    for w in range(1, WRITERS + 1):
        lines = guest(observer, f"cat /tmp/stream-{w}").splitlines()
        require(bool(lines), "no traffic")
        _, pid, port, token = lines[0].split("|")
        require(
            all(line == f"{i}|{pid}|{port}|{token}" for i, line in enumerate(lines, 1)),
            "receipt gap or session changed",
        )
        report["receipts"].append([w, len(lines), int(pid), int(port), token])


def start(observer, cmd):
    return subprocess.Popen(
        ["vx", "machine", "exec", observer, "--", "sh", "-ec", script(cmd)]
    )


def check(r):
    rows = r["receipts"]
    require(
        rows == r["ledger"]
        and len(rows) == WRITERS
        and sum(row[1] for row in rows) == r["total"],
        "traffic ledger mismatch",
    )
    require([row[0] for row in rows] == list(range(1, WRITERS + 1)), "wrong writers")
    for k in (2, 3, 4):
        require(
            len({row[k] for row in rows if row[k]}) == WRITERS, "reused traffic session"
        )
    prior = [0] * WRITERS
    for t in r["turns"]:
        a, b, c = t["before"], t["armed"], t["after"]
        require(
            len(a) == len(b) == len(c) == WRITERS and t["sample_s"] >= 5, "short sample"
        )
        require(
            all(
                low <= x < y < z <= row[1]
                for low, x, y, z, row in zip(prior, a, b, c, rows)
            ),
            "traffic stalled or went backwards",
        )
        prior = c
