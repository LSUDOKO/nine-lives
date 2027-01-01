"""One TCP session for the whole trial. No retry or reconnect."""
import json
import os
import secrets
import socket
import struct
import sys
import time
from pathlib import Path


def service_mode(conn, mode, workers):
    """Configure the lab service between windows, before any timed requests."""
    if mode not in ("default", "nodelay", "isolated", "split2", "split4", "tcp-stock", "tcp-40", "tcp-20"):
        raise ValueError("bad service mode")
    if len(workers) != 3:
        raise RuntimeError("expected two CPU workers and one disk worker")
    for tid in workers:
        os.sched_setaffinity(tid, {1, 2, 3} if mode == "isolated" else {0, 1, 2, 3})
    os.sched_setaffinity(0, {0} if mode == "isolated" else {0, 1, 2, 3})
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, int(mode != "default"))


def timers(conn, mode, original):
    """Linux 6.17 per-socket RTO floor and delayed ACK cap, both in us."""
    options = (45, 46)
    def read():
        return tuple(conn.getsockopt(socket.IPPROTO_TCP, opt) for opt in options)
    if original is None:
        original = read()
    policy = {"tcp-stock": original, "tcp-40": (40000, 8000), "tcp-20": (20000, 8000)}
    for opt, value in zip(options, policy[mode]):
        conn.setsockopt(socket.IPPROTO_TCP, opt, value)
    actual = read()
    if actual != policy[mode]:
        raise RuntimeError(f"unexpected TCP timers {actual}")
    return original, actual


def retransmits(conn):
    # Linux tcp_info.tcpi_total_retrans is a u32 at byte 100.
    return struct.unpack_from("=I", conn.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 104), 100)[0]


def serve(listener, mib=128):
    area = bytearray(mib << 20)
    expected = os.urandom(len(area) // 4096)
    area[::4096] = expected
    if "publish_pages" in globals():
        publish_pages(area)
    parallel = checker(area, expected, SCAN) if "SCAN" in globals() else None
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    token = secrets.token_hex(16)
    conn, _ = listener.accept()
    if globals().get("IMMEDIATE_REPLIES"):
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    with conn, conn.makefile("rb") as requests:
        seq = 0
        mode = None
        original = None
        for line in requests:
            if globals().get("SERVICE_PROFILE") and line.startswith(b"mode "):
                if "workers" not in globals():
                    raise RuntimeError("service control requires the load generator")
                mode = line.decode().strip().split()[1]
                service_mode(conn, mode, workers)
                ack = [mode, retransmits(conn)]
                if mode.startswith("tcp-"):
                    original, actual = timers(conn, mode, original)
                    ack.append(actual)
                conn.sendall(json.dumps(ack).encode() + b"\n")
                continue
            seq += 1
            if mode:
                start = time.monotonic_ns()
                cpu = time.thread_time_ns()
            if mode in ("split2", "split4"):
                valid = parallel(int(mode[-1]))
            else:
                valid = area[::4096] == expected
            if int(line) != seq or not valid:
                raise RuntimeError("out-of-order request or memory mismatch")
            reply = [seq, token, boot, len(expected)]
            if mode:
                used = time.thread_time_ns() - cpu
                reply.append([time.monotonic_ns()-start, used, retransmits(conn)])
            conn.sendall(json.dumps(reply).encode() + b"\n")


def sample(conn, replies, seq, identity):
    start = time.monotonic_ns()
    conn.sendall(f"{seq}\n".encode())
    data = replies.readline()
    elapsed = time.monotonic_ns() - start
    number, token, boot, pages = json.loads(data)
    if number != seq or [token, boot, pages] != identity:
        raise RuntimeError("unexpected reply or identity")
    return elapsed


def fixed_window(conn, replies, identity, seq, flag, period_ns=20_000_000, ready=None, profile=None):
    """Schedule arrivals independently of replies, then drain every request."""
    from concurrent.futures import ThreadPoolExecutor

    def receive(expected):
        data = replies.readline()
        received = time.monotonic_ns()
        number, *who = json.loads(data)
        if profile is not None:
            profile.append(who.pop())
        if number != expected or who != identity:
            raise RuntimeError("unexpected reply or identity")
        return received - start

    samples = []
    pending = []
    confirmed = None
    with ThreadPoolExecutor(max_workers=1) as reader:
        start = time.monotonic_ns()
        due = 0
        while True:
            remaining = start + due - time.monotonic_ns()
            if remaining > 0:
                time.sleep(remaining / 1e9)
                continue
            if confirmed is None and flag.exists():
                confirmed = time.monotonic_ns() - start
            if confirmed is not None and due >= confirmed + 10**9:
                break
            sent = time.monotonic_ns() - start
            if sent > 60_000_000_000:
                raise TimeoutError("schedule exceeded window")
            if len(pending) >= 256:
                pending[-256][1].result(timeout=0)
            seq += 1
            conn.sendall(f"{seq}\n".encode())
            pending.append((sent, reader.submit(receive, seq)))
            # The operator may kill the monitor immediately on seeing ready.
            if due == 0 and ready is not None:
                ready()
            due += period_ns
        for sent, reply in pending:
            samples.append([sent, reply.result() - sent])
    return dict(last=seq, samples=samples, confirmed_ns=confirmed,
                end_ns=time.monotonic_ns()-start, period_ns=period_ns)


def observe(host, count, fixed=False, modes=None):
    with socket.create_connection((host, 7501), 20) as conn, conn.makefile("rb") as replies:
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        conn.sendall(b"1\n")
        first, token, boot, pages = json.loads(replies.readline())
        if first != 1 or not token or not boot or pages != 32768:
            raise RuntimeError("invalid warmup")
        identity = [token, boot, pages]
        seq = 1
        original = None
        for index in range(count):
            flag = Path(f"/tmp/recovered-{index}")
            if flag.exists():
                raise RuntimeError("stale flag")
            samples = []
            def ready():
                print(json.dumps(["ready", index]), flush=True)

            if fixed:
                trace = None
                if modes:
                    conn.sendall(f"mode {modes[index]}\n".encode())
                    mode, tx, *peer = json.loads(replies.readline())
                    if mode.startswith("tcp-"):
                        original, actual = timers(conn, mode, original)
                        if peer != [list(actual)]:
                            raise RuntimeError("different endpoint timers")
                    if mode != modes[index]:
                        raise RuntimeError("server mode mismatch")
                    rx = retransmits(conn)
                    trace = []
                row = fixed_window(conn, replies, identity, seq, flag, ready=ready, profile=trace)
                if trace is not None:
                    if mode.startswith("tcp-"):
                        row["timers_us"] = actual
                        row["default_us"] = original
                    row.update(service=trace, server_retrans_start=tx,
                               client_retrans=retransmits(conn)-rx)
                seq = row["last"]
                print(json.dumps(dict(row, index=index, identity=identity)), flush=True)
                continue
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
                if len(samples) == 1:
                    ready()
                time.sleep(0.01)
            print(json.dumps(dict(index=index, last=seq, identity=identity, samples=samples,
                                  confirmed_ns=confirmed-start, end_ns=now-start)), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        with socket.create_server(("0.0.0.0", 7501)) as listener:
            serve(listener)
        time.sleep(600)
    else:
        observe(sys.argv[1], int(sys.argv[2]), sys.argv[3:4] == ["fixed"],
                json.loads(sys.argv[4]) if len(sys.argv) == 5 else None)
