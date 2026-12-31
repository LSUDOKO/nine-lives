"""One TCP session for the whole trial. No retry or reconnect."""
import json
import os
import secrets
import socket
import sys
import time
from pathlib import Path


def serve(listener, mib=128):
    area = bytearray(mib << 20)
    expected = os.urandom(len(area) // 4096)
    area[::4096] = expected
    if "publish_pages" in globals():
        publish_pages(area)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    token = secrets.token_hex(16)
    conn, _ = listener.accept()
    with conn, conn.makefile("rb") as requests:
        for seq, line in enumerate(requests, 1):
            if int(line) != seq or area[::4096] != expected:
                raise RuntimeError("out-of-order request or memory mismatch")
            conn.sendall(json.dumps([seq, token, boot, len(expected)]).encode() + b"\n")


def sample(conn, replies, seq, identity):
    start = time.monotonic_ns()
    conn.sendall(f"{seq}\n".encode())
    data = replies.readline()
    elapsed = time.monotonic_ns() - start
    number, token, boot, pages = json.loads(data)
    if number != seq or [token, boot, pages] != identity:
        raise RuntimeError("unexpected reply or identity")
    return elapsed


def observe(host, count):
    with socket.create_connection((host, 7501), 20) as conn, conn.makefile("rb") as replies:
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        conn.sendall(b"1\n")
        first, token, boot, pages = json.loads(replies.readline())
        if first != 1 or not token or not boot or pages != 32768:
            raise RuntimeError("invalid warmup")
        identity = [token, boot, pages]
        seq = 1
        for index in range(count):
            flag = Path(f"/tmp/recovered-{index}")
            if flag.exists():
                raise RuntimeError("stale flag")
            samples = []
            print(json.dumps(["ready", index]), flush=True)
            start = time.monotonic_ns()
            confirmed = None
            while True:
                now = time.monotonic_ns()
                if confirmed is None and flag.exists():
                    confirmed = now
                if confirmed is not None and now - confirmed >= 1_000_000_000:
                    break
                if now - start > 60_000_000_000:
                    raise TimeoutError("operator did not confirm recovery")
                seq += 1
                samples.append([now-start, sample(conn, replies, seq, identity)])
                time.sleep(0.01)
            print(json.dumps(dict(index=index, last=seq, identity=identity, samples=samples,
                                  confirmed_ns=confirmed-start, end_ns=now-start)), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        with socket.create_server(("0.0.0.0", 7501)) as listener:
            serve(listener)
        time.sleep(600)
    else:
        observe(sys.argv[1], int(sys.argv[2]))
