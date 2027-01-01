"""Prepended to the server in --heavy trials on a disposable guest."""
import hashlib
import json
import mmap
import os
import threading
from pathlib import Path

counts = [0, 0, 0]


def burn(slot):
    data = os.urandom(1 << 20)
    while True:
        hashlib.sha256(data).digest()
        counts[slot] += 1


def write_read():
    block = 256 << 10
    buf = mmap.mmap(-1, block)
    fd = os.open("/var/tmp/load", os.O_CREAT | os.O_RDWR | os.O_DIRECT, 0o600)
    progress = Path("/tmp/progress.new")
    while True:
        offset = counts[2] % 192 * block
        expected = os.urandom(block)
        buf[:] = expected
        if os.pwritev(fd, [buf], offset) != block:
            raise IOError("short write")
        os.fdatasync(fd)
        buf[:] = bytes(block)
        if os.preadv(fd, [buf], offset) != block or buf[:] != expected:
            raise IOError("direct read mismatch")
        counts[2] += 1
        progress.write_text(json.dumps(counts))
        progress.replace("/tmp/progress")


def guarded(task, *args):
    try:
        task(*args)
    finally:
        os._exit(1)


workers = []
for work in [(burn, 0), (burn, 1), (write_read,)]:
    worker = threading.Thread(target=guarded, args=work, daemon=True)
    worker.start()
    workers.append(worker.native_id)
