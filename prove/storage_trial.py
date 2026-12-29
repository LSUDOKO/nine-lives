"""Bound the storage fault injector to one verified systemd service process."""
import os
import signal
import subprocess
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


def start():
    systemctl("reset-failed")
    systemctl("start")
    return main_pid()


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
