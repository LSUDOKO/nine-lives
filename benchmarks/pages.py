"""Guest workload. The timed section reads one byte from every 4 KiB page."""
import json
import os
import socket
import time
from pathlib import Path

STEP = 4096


def sweep(region, reference):
    start = time.perf_counter_ns()
    result = region[::STEP]
    elapsed = time.perf_counter_ns() - start
    if result != reference:
        raise RuntimeError("page contents changed")
    return elapsed


def serve():
    region = bytearray(128 << 20)
    reference = os.urandom(len(region) // STEP)
    region[::STEP] = reference
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    sweep(region, reference)
    with socket.create_server(("127.0.0.1", 7501)) as listener:
        for number in range(1, 1001):
            conn, _ = listener.accept()
            with conn:
                first = sweep(region, reference)
                second = sweep(region, reference)
                conn.sendall(json.dumps(dict(seq=number, boot=boot, pages=len(reference),
                                             first_ns=first, second_ns=second)).encode() + b"\n")


if __name__ == "__main__":
    serve()
