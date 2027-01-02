#!/usr/bin/env python3
"""What a series of lost servers showed: summary.py FILE.jsonl"""
import json, sys

KINDS = dict(reset="Linux reset at once (`sysrq b`)", panic="A kernel panic (`sysrq c`)",
             cut="Cut from the network for 20 s", worker="virtax's worker and storage server killed",
             restart="The same, and started again at once", standby="The server that stands by reset")


def turns(path):
    return [json.loads(line) for line in open(path)]


def table(said):
    rows = []
    for kind in KINDS:
        of = [turn for turn in said if turn["kind"] == kind]
        if of:
            waits = [turn["client_waited_s"] for turn in of if turn["client_waited_s"]]
            rows.append(dict(kind=kind, good=sum(turn["ok"] for turn in of), turns=len(of), moved=sum(turn["ran_on"] != turn["runs_on"] for turn in of),
                             waits=(min(waits), max(waits)) if waits else None))
    return rows


def totals(said):
    return dict(turns=len(said), good=sum(turn["ok"] for turn in said), asked=sum(turn["asked"] for turn in said), wrong=sum(turn["wrong"] or 0 for turn in said),
                protected=sum(turn["before"]["answers"] for turn in said if turn.get("before")), lines=said[-1]["disk"]["lines"], bad=said[-1]["disk"]["bad"])


if __name__ == "__main__":
    said = turns(sys.argv[1])
    print("| What happens to the server | Survived | Went to the other server | The client waited |\n| --- | ---: | ---: | ---: |")
    for row in table(said):
        print(f"| {KINDS[row['kind']]} | **{row['good']} of {row['turns']}** | {row['moved']} | {row['waits'][0]:.1f} to {row['waits'][1]:.1f} s |" if row["waits"] else
              f"| {KINDS[row['kind']]} | **{row['good']} of {row['turns']}** | {row['moved']} | under 1 s |")
    print(totals(said))
