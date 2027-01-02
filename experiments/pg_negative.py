"""Run the same observer on stock Virtax without a standby."""

import json
import subprocess
import time
from pathlib import Path

from experiments.pg_chain.run import (
    CLIENTS,
    cut,
    guest,
    lost,
    provision,
    require,
    script,
    wait_for,
)


def main(r):
    _, observer, cmd = provision(r)
    proc = subprocess.Popen(
        ["vx", "machine", "exec", observer, "--", "sh", "-ec", script(cmd)]
    )
    try:
        wait_for(
            lambda: (
                guest(observer, "ls /tmp/open1-* 2>/dev/null|wc -l") == str(CLIENTS)
            ),
            "clients",
        )
        r["before"] = guest(observer, "cat /tmp/evidence-*").splitlines()
        require(
            len([x for x in r["before"] if x.startswith("open|")]) == CLIENTS,
            "no live clients",
        )
        r.update(cut("pg1"))
        guest(observer, "touch /tmp/release1")
        time.sleep(15)
        r["after"] = guest(observer, "cat /tmp/evidence-*").splitlines()
        require(
            lost("pg1") and r["before"] == r["after"], "unexpected surviving output"
        )
        r["no_progress_seconds"] = 15
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    report = {}
    try:
        main(report)
    finally:
        Path("unprotected.json").write_text(json.dumps(report))
