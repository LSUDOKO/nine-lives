"""Reconcile the witness on the protected host and reject silent controls."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments.payment_loss import verify


def positive_pid(pid):
    return type(pid) is int and pid > 0


def audit(held, control):
    if held.get("mode") != "held" or "expected_loss" in held:
        raise ValueError("wrong protected trial")
    verify(held)
    events = held["events"] + held["retry_events"]
    if (any(not positive_pid(e["monitor"]) or "stopped" in e for e in events)
            or len({e["monitor"] for e in events}) != len(events)):
        raise ValueError("missing or reused monitor identity")
    if (control.get("mode") != "control" or control.get("passed") is not False
            or control.get("expected_loss") is not True or "result" in control
            or not control["server"] or not control["observer"]
            or control["server"] == control["observer"] or control["retry_events"] != []):
        raise ValueError("missing unprotected control")
    first, stop = control["events"]
    pid, keeper = first["monitor"], stop["keeper"]
    if (not positive_pid(pid) or not positive_pid(keeper) or pid == keeper
            or first != dict(number=1, action="control", phase="committed", life=1, monitor=pid)
            or stop != dict(number=2, action="kill", phase="rollback", previous=pid, keeper=keeper,
                            members=sorted([pid, keeper]), exits=2, stopped=True)
            or stop["stopped"] is not True):
        raise ValueError("missing paired loss at the first rollback")
    return {"paired_losses": [e["number"] for e in events if e["action"] == "kill"],
            "renewals": [e["number"] for e in events if e["action"] == "renew"],
            "final_balances_cents": held["result"]["retries"][-1]["balances"],
            "control_stopped_at": stop["number"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    print(json.dumps(audit(*(json.loads((directory / f"{mode}.json").read_text())
                             for mode in ("held", "control"))), indent=2))
