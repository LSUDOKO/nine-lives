"""Independent checks of the psql transcript, ledger and worker identities."""

from experiments.continuity import require
from experiments.pg_chain import traffic


def audit(r):
    require(
        r["machine"] != r["observer"]
        and r["boot"]
        and r["address"]
        and r["clean"] is True
        and r["removed"] == [True] * 3,
        "missing final checks",
    )
    require(len(r["turns"]) == 3, "incomplete chain")
    sessions, ports, tokens, xids = set(), set(), set(), {}
    require(len(r["client"]) == 16 * 13, "missing client observations")
    for w in range(1, 17):
        lines = [row for row in r["client"] if int(row[1]) == w]
        start = lines.pop(0)
        require(start[0] == "start" and len(start) == 5, "bad greeting")
        pid, port, token = start[2:]
        sessions.add(int(pid))
        ports.add(int(port))
        tokens.add(token)
        for n in range(1, 4):
            ack, opened, resumed, done = lines[4 * (n - 1) : 4 * n]
            require(
                ack == ["ack", str(w), str(-n), pid, port, token]
                and done == ["ack", str(w), str(n), pid, port, token]
                and opened[:-1] == ["open", str(w), str(n), pid, port, token]
                and resumed == ["live"] + opened[1:],
                "reconnect or transaction changed",
            )
            xids[w, n] = int(opened[-1])
    require(
        len(sessions) == len(ports) == len(tokens) == 16
        and min(sessions) > 0
        and min(ports) > 0
        and len(set(xids.values())) == 48,
        "repeated identity",
    )
    require(
        r.get("environment", "namespaces") in ("namespaces", "ec2"),
        "unknown environment",
    )
    external = r.get("environment") == "ec2"
    if external:
        require(
            set(r["host_boot_ids"]) == set(r["instances"])
            and len(set(r["host_boot_ids"].values())) == 5
            and all(r["host_boot_ids"].values())
            and r["final_states"]
            == {f"pg{i}": "terminated" if i <= 3 else "running" for i in range(1, 6)},
            "incomplete host evidence",
        )
        require(
            set(r["instances"]) == {f"pg{i}" for i in range(1, 6)}
            and len(set(r["instances"].values())) == 5,
            "invalid EC2 hosts",
        )
    for n, t in enumerate(r["turns"], 1):
        if external:
            require(
                t["instance"] == r["instances"][t["old"]]
                and t["observed_state"] in ("shutting-down", "terminated"),
                "wrong EC2 loss",
            )
        else:
            require(
                t["processes"].count("virtax-worker") >= 2
                and t["active"][0] != t["vmm"],
                "worker survived",
            )
        require(
            t["old"] == f"pg{n}"
            and t["new"] == f"pg{n + 1}"
            and t["removed"] is True
            and t["sessions"] == sorted(sessions)
            and t["boot"] == r["boot"]
            and t["address"] == r["address"]
            and t["elapsed_ms"] > 0
            and len(t["active"]) == 1
            and t["vmm"] > 0
            and t["active"][0] > 0,
            "missing takeover",
        )
        if n > 1:
            require(r["turns"][n - 2]["active"] == [t["vmm"]], "broken ownership chain")
    require(
        r["wallets"]
        == [
            [i, 10000 - (1 if i > 0 else -1) * (3 * abs(i) + 6)]
            for i in range(-16, 17)
            if i
        ],
        "bad wallets",
    )
    require(
        [row[:3] for row in r["payments"]]
        == [
            [w, n, w + n if n > 0 else 0]
            for w in range(1, 17)
            for n in (-3, -2, -1, 1, 2, 3)
        ]
        and all(xids[w, n] == x for w, n, _, x in r["payments"] if n > 0),
        "bad ledger",
    )
    if "load_writers" in r or "receipts" in r or any("armed" in t for t in r["turns"]):
        require(r["load_writers"] == traffic.WRITERS, "wrong load")
        traffic.check(r)
        for _, _, pid, port, token in r["receipts"]:
            require(
                pid not in sessions and port not in ports and token not in tokens,
                "writer overlaps held session",
            )


def verify_loaded(record, receipts, environment):
    require(
        record.get("environment") == environment and record.get("passed") is True,
        "incomplete run or wrong failure environment",
    )
    require(record.get("load_writers") == traffic.WRITERS, "missing load")
    audit(record)
    traffic.replay(record, receipts)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(
        description="Reconcile every SQL receipt against a loaded chain."
    )
    parser.add_argument("directory", type=Path)
    parser.add_argument("--environment", choices=["ec2", "namespaces"], required=True)
    args = parser.parse_args()
    record = json.loads((args.directory / "chain.json").read_text())
    verify_loaded(record, args.directory / "receipts.tsv.gz", args.environment)
    print(
        f"{args.environment} / 3 losses / 48 held transfers / {record['total']} traffic receipts"
    )
