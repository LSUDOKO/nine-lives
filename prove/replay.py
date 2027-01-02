"""Audit archived guest evidence and replay thresholds without a virtax installation."""
import math
import random

from benchmarks.first_touch import summarize
from prove.guest.ledger import CASES, RETRIES


def budget(events, limit):
    """Count misses per recovery, never treating keeper-only events as zero waits."""
    if not math.isfinite(limit) or limit <= 0:
        raise ValueError("expected a finite positive budget")
    pauses = waits = hidden = total = 0
    for event in events:
        if event["target"] == "keeper":
            continue
        pause, wait = event["standstill_ms"], event["waited_ms"]
        if not all(math.isfinite(x) and x > 0 for x in (pause, wait)):
            raise ValueError("invalid recovery time")
        total += 1
        pauses += pause > limit
        waits += wait > limit
        hidden += pause <= limit < wait
    if not total:
        raise ValueError("no recoveries")
    return total, pauses, waits, hidden


def transfers(report, *, legacy=False):
    result = report["result"]
    if (report["passed"] is not True or not report["server"] or not report["observer"]
            or report["server"] == report["observer"] or not result["boot"] or not result["session"]
            or len(report["events"]) != len(CASES)):
        raise ValueError("missing transaction evidence")
    expected = []
    for n, (event, (action, phase)) in enumerate(zip(report["events"], CASES), 1):
        if (event["number"], event["life"], event["action"], event["phase"]) != (n, n, action, phase):
            raise ValueError(f"unexpected transition at transfer {n}")
        if action != "control" and (event["monitor"] <= 0 or not event["standstill_us"] > 0):
            raise ValueError(f"missing handoff at transfer {n}")
        if phase != "rollback":
            expected.append([n, n * 17])
    total = sum(amount for _, amount in expected)
    if result["receipts"] != expected or result["balances"] != [10000 - total, total]:
        raise ValueError("ledger does not reconcile")
    if not legacy or "retry_events" in report or "retries" in result:
        return retry_total(report, expected)
    return total


def retry_total(report, committed):
    rows = report["result"].get("retries", [])
    events = report.get("retry_events", [])
    if len(rows) != len(RETRIES) or len(events) != len(RETRIES):
        raise ValueError("missing retry evidence")
    receipts = committed.copy()
    for n, (event, row, (action, phase)) in enumerate(zip(events, rows, RETRIES), len(CASES)+1):
        if ((event["number"], event["action"], event["phase"], event["life"]) != (n, action, phase, n)
                or event["monitor"] <= 0 or event["standstill_us"] <= 0 or row["number"] != n):
            raise ValueError("wrong handoff at retry")
        payment = [n, 17*n]
        prior = receipts + [payment] if phase == "committed" else receipts.copy()
        receipts.append(payment)
        for state, ledger in ((row["before"], prior), (row, receipts)):
            total = sum(cents for _, cents in ledger)
            if state["receipts"] != ledger or state["balances"] != [10000-total, total]:
                raise ValueError("retry ledger does not reconcile")
        first = "duplicate" if phase == "committed" else "applied"
        if row["decisions"] != [first, "duplicate", "conflict"]:
            raise ValueError("incorrect retry outcomes")
    return total


def sweeps(report):
    rows, warm = report["rows"], report["warmup"]
    if (report["pairs"] != 20 or len(rows) != 40 or warm["seq"] != 1 or warm["pages"] != 32768
            or not warm["boot"] or warm["boot"] != rows[0]["boot"] or report["seed"] != 29):
        raise ValueError("incomplete first-touch run")
    rng = random.Random(report["seed"])
    life = 1
    for i in range(0, len(rows), 2):
        for row, mode in zip(rows[i:i+2], rng.sample(["kill", "control"], 2)):
            if mode == "kill":
                life += 1
                if not row["standstill_us"] > 0:
                    raise ValueError("missing standstill")
            elif "standstill_us" in row:
                raise ValueError("standstill on control")
            if row["mode"] != mode or row["life"] != life:
                raise ValueError("unexpected sweep order or life")
    computed = summarize(rows)
    if computed != report["summary"]:
        raise ValueError("first-touch summary mismatch")
    return computed["median_paired_first_delta_ms"]
