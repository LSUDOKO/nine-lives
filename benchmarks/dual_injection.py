"""Stop the entire monitor so it cannot replace a killed keeper during injection."""
import os
import select
import signal
import time
from contextlib import ExitStack
from pathlib import Path


def stopped(tasks):
    return bool(tasks) and all(
        (task / "stat").read_text().rsplit(")", 1)[1].split()[0] == "T"
        for task in tasks
    )


def interrupt(pid, target):
    with ExitStack() as stack:
        def pin(process):
            fd = os.pidfd_open(process)
            stack.callback(os.close, fd)
            return fd

        monitor = pin(pid)
        signal.pidfd_send_signal(monitor, signal.SIGSTOP)
        try:
            until = time.monotonic() + 3
            root = Path(f"/proc/{pid}/task")
            while True:
                tasks = list(root.iterdir())
                if stopped(tasks) and set(tasks) == set(root.iterdir()):
                    break
                if time.monotonic() >= until:
                    raise RuntimeError("monitor failed to stop")
                time.sleep(.001)
            slots = {}
            for task in tasks:
                for child in (task / "children").read_text().split():
                    name = Path(f"/proc/{child}/comm").read_text().strip()
                    if name in ("virtax-keeper", "virtax-spare"):
                        if name in slots:
                            raise RuntimeError("duplicate keeper")
                        slots[name] = pin(int(child))
            if set(slots) != {"virtax-keeper", "virtax-spare"}:
                raise RuntimeError("expected both keepers before the kill")
            for name, fd in slots.items():
                if target == "all-three" or name == "virtax-" + target:
                    signal.pidfd_send_signal(fd, signal.SIGKILL)
                    if not select.select([fd], [], [], 3)[0]:
                        raise RuntimeError("keeper still alive")
            signal.pidfd_send_signal(monitor, signal.SIGKILL)
        except BaseException:
            signal.pidfd_send_signal(monitor, signal.SIGCONT)
            raise
