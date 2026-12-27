"""Splits the standstill of each kill into its stages, from the log of a machine's monitors.

    python3 stages.py /run/virtax/vmm/MACHINE.log > stages.json

The keeper and each new monitor say what they took. What is left between them, from the start of
the new process to its first order, is `start`: it is not measured but follows from the rest.
"""
import json, re, sys
from datetime import datetime

STAGES = "read", "stop", "start", "prepare", "restore"
lines = [re.sub(r"\x1b\[[0-9;]*m", "", line) for line in open(sys.argv[1])]
keeper = {m[1]: (int(m[2]), int(m[3])) for line in lines if (m := re.match(
    r"virtax-keeper: monitor (\d+) died; its machine was read in (\d+) us, what served it stopped in (\d+) us", line))}
prepared, kills = None, []
for line in lines:
    if not re.search(r'how="prepared"|lives on', line):
        continue
    at = datetime.fromisoformat(line[:26]).timestamp() * 1e6
    if 'how="prepared"' in line:
        prepared = at, int(re.search(r"total_us=(\d+)", line)[1])
    elif prepared and (dead := re.search(r"before=(\d+)", line)[1]) in keeper:
        still = int(re.search(r"standstill_us=(\d+)", line)[1])
        read, stop = keeper[dead]
        start = prepared[0] - prepared[1] - (at - still) - read - stop
        kills.append([read, stop, round(start), prepared[1], round(at - prepared[0])])
        assert abs(sum(kills[-1]) - still) < 3 and min(kills[-1]) >= 0, line
print(json.dumps(dict(unit="us", stages=STAGES, kills=kills), separators=(",", ":")))
