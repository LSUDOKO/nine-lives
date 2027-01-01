"""Audit this failed witness independently of the monitor survival summary."""
import json
from pathlib import Path

record = json.loads(Path(__file__).with_name("kills.json").read_text())
kills = record["kills"]
broken = record["broken"]
failed = [name for name, passed in record["checks"].items() if not passed]
if (len(kills) != 1000 or not all(row["survived"] for row in kills)
        or broken != "after 293.0 s: timed out" or len(failed) != 5
        or record["steps"] is not None or any(v is not None for v in record["disk"].values())):
    raise ValueError("expected the original timed-out run with missing guest evidence")

print(f'{len(kills)} monitor recoveries. Client failed {broken}.')
for name in failed:
    print("Failed check:", name)
print("Longest completed response (ms):", max(took for _, took in record["slow"]))
print("Maximum standstill (ms):", max(row["standstill_ms"] for row in kills))
print("Last injection (s):", kills[-1]["t_ms"] / 1000)
print("Latest adjusted request start (s):", max(at for at, _ in record["slow"]) / 1000)
print("Approximate client time before adjustment (s):",
      round(max(at for at, _ in record["slow"]) / (1 + record["drift"]) / 1000, 3))

short = json.loads(Path(__file__).with_name("short.json").read_text())
journal = json.loads(Path(__file__).with_name("short.lives").read_text())
last = short["kills"][-1]
transition = journal["deaths"][-1]
if (len(short["kills"]) != 63 or sum(k["survived"] for k in short["kills"]) != 62
        or last["survived"] is not False or last["keepers_killed_at_work"] != 2
        or last["pid"] != transition["pid"] or journal["monitor"] == last["pid"]
        or short["broken"] != "after 78.4 s: timed out"
        or short["checks"]["every kill was survived"] is not False):
    raise ValueError("short run no longer matches the failed handoff")
print("Short run stopped at round 63.", short["broken"])
print("Journal transition:", last["pid"], "to", journal["monitor"],
      "in", transition["standstill_us"] / 1000, "ms. Continued service unverified.")
