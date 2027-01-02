"""What it costs a machine that another server stands by with it, and what the quiet rounds take off that.

    sudo -E python3 -m experiments.pg_chain.quiet TRIAL     on a hosted runner, after IMAGE=python:3.13-alpine experiments/pg_chain/nodes

Three machines, one after the other, in an order that turns with the trial: nobody stands by; a server stands by and
the machine is held every 40 ms; a server stands by and it is held as soon as it has something to send.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

from experiments.pg_chain.guarded import machine, stands_by
from experiments.pg_chain.run import wait_for
from prove.lab import address, made, vx

ARMS = {"alone": "pg3", "every 40 ms": "pg2", "as released": "pg1"}  # experiments/pg_chain/worker sets pg2 to the old way.
SECONDS = 8
SERVER = """
import socketserver
class One(socketserver.StreamRequestHandler):
    disable_nagle_algorithm = True
    def handle(self):
        for line in self.rfile: self.wfile.write(line)
class All(socketserver.ThreadingTCPServer): daemon_threads = allow_reuse_address = True
All(('', 7000), One).serve_forever()
"""
ASK = """
import json, socket, sys, time
one = socket.create_connection((sys.argv[1], 7000), 20); one.setsockopt(6, 1, 1); answers = one.makefile()
def ask(n):
    began = time.perf_counter(); one.sendall(b'%%d\\n' %% n); assert answers.readline() == f'{n}\\n'
    return (time.perf_counter() - began) * 1000
def spread(took): took.sort(); return dict(asked=len(took), p50_ms=round(took[len(took) // 2], 2), p99_ms=round(took[len(took) * 99 // 100], 2))
now_and_then = []
for n in range(60 if len(sys.argv) < 3 else 1): time.sleep(0.15); now_and_then.append(ask(n))
without_a_pause, until = [], time.time() + %d
while time.time() < until: without_a_pause.append(ask(len(without_a_pause)))
print(json.dumps(dict(now_and_then=spread(now_and_then), without_a_pause=spread(without_a_pause))))
""" % SECONDS
SPIN = """
import hashlib, time
chain, n, until = b'', 0, time.monotonic() + %d
while time.monotonic() < until:
    for _ in range(1000): chain = hashlib.sha256(chain).digest()
    n += 1000
print(n // %d)
""" % (SECONDS, SECONDS)
WRITE = """
import os, time
file, n, until = os.open('/var/tmp/synced', os.O_RDWR | os.O_CREAT, 0o600), 0, time.monotonic() + %d
while time.monotonic() < until: os.pwrite(file, os.urandom(4096), n %% 4096 * 4096); os.fdatasync(file); n += 1
print(n // %d)
""" % (SECONDS, SECONDS)


def inside(one, code, *words):
    return vx("machine", "exec", one, "--", "python3", "-c", code, *words)


def main():
    turn = int(sys.argv[1])
    net = made("network", "create", "--name", "quiet")
    disk = Path("/run/pg-chain/disk").read_text().strip()
    vx("node", "exclude", "worker-0")  # virtax's own worker cannot stand by.
    other = made("disk", "copy", disk, "--name", "quiet-asks")
    vx("disk", "wait", other)
    asks = machine("quiet-asks", other, net, "pg5", "--wait", "--", "sleep", "infinity")
    vx("node", "exclude", "pg5")
    arms = list(ARMS.items())
    said = {}
    for arm, node in arms[turn % 3:] + arms[:turn % 3]:
        own = made("disk", "copy", disk, "--name", f"quiet-{node}")
        vx("disk", "wait", own)
        label = [] if arm == "alone" else ["--label", "standby=true"]
        one = machine(f"quiet-{node}", own, net, node, *label, "--wait", "--", "python3", "-c", SERVER)
        began = time.time()
        if label:
            subprocess.run(["vx", "machine", "move", one], check=True, timeout=60)
            wait_for(lambda node=node, began=began: stands_by(node, began), f"nobody stands by for {node}", 60)
        time.sleep(2)
        said[arm] = {"hashes a second": int(inside(one, SPIN)), "synced writes a second": int(inside(one, WRITE)), **json.loads(inside(asks, ASK, address(one)))}
        # And both at once: what the rounds that an answer calls for take from a busy machine.
        busy = subprocess.Popen(["vx", "machine", "exec", one, "--", "python3", "-c", SPIN], text=True, stdout=subprocess.PIPE)
        both = json.loads(inside(asks, ASK, address(one), "both"))["without_a_pause"]
        said[arm]["both at once"] = {"hashes a second": int(busy.communicate(timeout=60)[0]), **both}
        print(arm, json.dumps(said[arm]), flush=True)
        vx("machine", "stop", one, "--force", "--wait")
    Path("quiet.json").write_text(json.dumps(dict(trial=turn, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), arms=said), indent=1))


if __name__ == "__main__":
    main()
