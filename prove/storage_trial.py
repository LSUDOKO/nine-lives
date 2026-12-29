"""Bound the storage fault injector to one verified systemd service process."""
import os
import signal
import subprocess
import time
from contextlib import contextmanager

UNIT = "virtax-storage"


def systemctl(*args):
    return subprocess.run(["systemctl", *args, UNIT], check=True, text=True,
                          stdout=subprocess.PIPE, timeout=30).stdout


def main_pid():
    pid = int(systemctl("show", "-p", "MainPID", "--value"))
    if pid <= 1:
        raise RuntimeError(f"{UNIT} has no safe MainPID ({pid})")
    return pid


def start(previous=None):
    # systemctl start can return while systemd is still reaping the old
    # process. Never use the old PID or a transient MainPID=0 as a target.
    deadline = time.monotonic() + 30
    while True:
        systemctl("reset-failed")
        systemctl("start")
        pid = int(systemctl("show", "-p", "MainPID", "--value"))
        if pid > 1 and pid != previous:
            return pid
        if time.monotonic() >= deadline:
            raise TimeoutError(f"{UNIT} has no new MainPID (last={pid}, previous={previous})")
        time.sleep(0.1)


@contextmanager
def pinned():
    pid = start()
    fd = os.pidfd_open(pid)
    try:
        if main_pid() != pid:
            raise RuntimeError(f"{UNIT} changed during selection")
        yield pid, fd
    finally:
        os.close(fd)


def inject(fd):
    signal.pidfd_send_signal(fd, signal.SIGKILL)
