"""A read-only service. Keep both sessions hot and use the first checked answer."""

import json
import socket
import sys
import threading
import time
from pathlib import Path

lock = threading.Condition()
seen = [[], []]
identity = [None, None]
errors = []
channels = []
first = []


def receive(i, conn):
    try:
        with conn.makefile("rb") as replies:
            for line in replies:
                seq, *who = json.loads(line)
                with lock:
                    if identity[i] is None:
                        identity[i] = who
                    if (
                        who != identity[i]
                        or not all(who)
                        or who[-1] != 32768
                        or seq != len(seen[i]) + 1
                    ):
                        raise ValueError("incorrect answer")
                    seen[i].append(time.monotonic_ns())
                    if seq == len(first) + 1:
                        first.append(i)
                    lock.notify_all()
            raise EOFError("stream lost")
    except (ValueError, OSError, EOFError, IndexError, TypeError) as e:
        with lock:
            errors.append(repr(e))
            lock.notify_all()


def drain(n):
    with lock:
        if (
            not lock.wait_for(lambda: errors or min(map(len, seen)) >= n, timeout=20)
            or errors
        ):
            raise ValueError(errors)


def ask(n):
    payload = f"{n}\n".encode()
    for conn in channels:
        conn.sendall(payload)


for slot, ip in enumerate(sys.argv[1:3]):
    sock = socket.create_connection((ip, 7501), 30)
    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    channels.append(sock)
    threading.Thread(target=receive, args=(slot, sock), daemon=True).start()
seq = 1
ask(seq)
drain(seq)
period = 20000000
for index in range(int(sys.argv[3])):
    marker = Path(f"/tmp/recovered-{index}")
    if marker.exists():
        raise ValueError("stale marker")
    start = time.monotonic_ns()
    sent = []
    confirmed = None
    base = seq
    while True:
        due = len(sent) * period
        remaining = due + start - time.monotonic_ns()
        if remaining > 0:
            time.sleep(remaining / 1e9)
            continue
        if confirmed is None and marker.exists():
            confirmed = time.monotonic_ns() - start
        if confirmed is not None and due >= confirmed + 10**9:
            break
        if due > 60 * 10**9 or errors:
            raise TimeoutError(errors)
        seq += 1
        sent.append(time.monotonic_ns() - start)
        ask(seq)
        if len(sent) == 1:
            print(json.dumps(["ready", index]), flush=True)
    drain(seq)
    replies = [[v - start for v in log[base:seq]] for log in seen]
    print(
        json.dumps(
            {
                "identity": identity,
                "last": seq,
                "sent": sent,
                "replies": replies,
                "winners": first[base:seq],
                "confirmed_ns": confirmed,
                "period_ns": period,
                "end_ns": time.monotonic_ns() - start,
            }
        ),
        flush=True,
    )
