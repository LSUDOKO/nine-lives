"""Two isolated Linux copies. Only the destination owns the external commit log."""

import hashlib
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from experiments.duplex import transact, transport
from experiments.fenced_point import require
from experiments.linux import active
from experiments.offsite import BOOT, start

FAST = os.environ.get("ACTIVE") == "yes"

IMAGE = Path("mail/ready-88/state.bin")


def image(op):
    subprocess.run(
        ["node", "experiments/relay/image.mjs", op, "ready-88", "420"],
        check=True,
        timeout=500,
    )


def connect(path):
    for _ in range(300):
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(45)
        try:
            s.connect(path)
            return s
        except (ConnectionRefusedError, FileNotFoundError):
            s.close()
            time.sleep(0.05)
    raise TimeoutError(path)


def audit(a, b):
    require(
        a["boot"] != b["boot"]
        and a["witness"] != b["witness"]
        and a["image"] == b["image"]
        and len(a["image"]) == 64,
        "wrong pair",
    )
    require(
        a["killed"]
        and "virtax-vmm" in a["loss"]["processes"]
        and b["missing"]
        and b["resume_ns"] > 0,
        "no failure",
    )
    require(
        a["states"] == b["states"][:6]
        and a["withheld"] == b["states"][6]
        and b["checkpoint"] == a["states"][:5]
        and b["elapsed_ns"] >= b["resume_ns"] > 0
        and len(b["states"]) == 11
        and len(a["states"]) == 6,
        "bad replay",
    )
    identity = a["states"][0][:3]
    require(
        identity[2] == 2 and len(identity[0]) == 36 and len(identity[1]) == 16,
        "invalid Linux identity",
    )
    for i, state in enumerate(b["states"]):
        require(state == identity + [i, 17 * i * (i + 1) // 2], "wrong memory")
    require(
        b["ledger"] == [[i, 1 if i < 6 else 2, 17 * i] for i in range(1, 11)],
        "bad receipts",
    )


def run(r, src):
    IMAGE.parent.mkdir(parents=True)
    vm = r["witness"] = start()
    if not src:
        image("receive")
        prior = transport("receive", "ready-1")
        require(
            hashlib.file_digest(IMAGE.open("rb"), "sha256").hexdigest()
            == prior["image"],
            "wrong stream",
        )
        r.update(prior)
    subprocess.run(
        ["sudo", "setfacl", "-m", f"u:{os.getuid()}:rw", "/dev/kvm"], check=True
    )
    args = [
        "qemu-system-x86_64",
        "-nodefaults",
        "-no-reboot",
        "-display",
        "none",
        "-accel",
        "kvm",
        "-cpu",
        "Nehalem",
        "-m",
        "512",
        "-smp",
        "2",
        "-S",
        "-qmp",
        "unix:control,server=on,wait=off",
        "-serial",
        "unix:port,server=on,wait=off",
        "-kernel",
        "linux.bz",
        "-initrd",
        "initrd",
        "-append",
    ]
    args += ["console=ttyS0 earlyprintk=serial loglevel=5 panic=-1 nokaslr"]
    if not src:
        args += ["-incoming", "defer"]
    p = subprocess.Popen(args)
    try:
        ctrl = connect("control").makefile("rwb", buffering=0)
        port = connect("port").makefile("rwb", buffering=0)
        require("QMP" in json.loads(ctrl.readline()), "missing QMP")

        def q(cmd, **kwargs):
            ctrl.write(
                json.dumps({"execute": cmd, "arguments": kwargs}).encode() + b"\n"
            )
            while True:
                msg = json.loads(ctrl.readline())
                if "error" in msg:
                    raise RuntimeError(msg)
                if "return" in msg:
                    return msg["return"]

        q("qmp_capabilities")
        require(q("query-kvm")["enabled"], "no KVM")

        def step(i):
            if i:
                port.write(bytes([active.amount(i)]))
            while True:
                line = port.readline()
                require(line, "serial closed")
                if b"STATE " in line:
                    line = line[line.index(b"STATE ") :]
                    break
                print(line[:180], flush=True)
            fields = line.decode().split()
            r["states"].append(fields[1:3] + list(map(int, fields[3:])))

        def wait():
            for _ in range(1200):
                state = q("query-migrate")
                if state.get("status") == "completed":
                    return
                if state.get("status") == "failed":
                    raise RuntimeError(state)
                time.sleep(0.05)
            raise TimeoutError("migration")

        if src:
            q("cont")
            for i in range(5):
                step(i)
                if i:
                    transact(vm, 1, i, str(17 * i).encode())
            q("stop")
            q("migrate", uri="exec:cat > " + str(IMAGE))
            wait()
            r["image"] = hashlib.file_digest(IMAGE.open("rb"), "sha256").hexdigest()
            image("send")
            transport("send", "ready-1", {"image": r["image"], "states": r["states"]})
            q("cont")
            require(
                transport("receive", "ask-5", seconds=320) == [5], "wrong next request"
            )
            step(5)
            transport("send", "reply-5", r["states"][-1])
            require(
                transport("receive", "ask-6", seconds=180) == [6], "wrong fault request"
            )
            step(6)
            r["withheld"] = r["states"].pop()
            p.kill()
            r["killed"] = p.wait() == -9
            subprocess.run(
                [
                    "sudo",
                    "--preserve-env=GITHUB_ACTIONS,ROLE",
                    "python3",
                    "-m",
                    "experiments.duplex",
                    "cut",
                ],
                check=True,
            )
            r["loss"] = json.loads(Path("loss.json").read_text())
            if FAST:
                transport("send", "ready-7", r["image"])
        else:
            q("migrate-incoming", uri="exec:cat " + str(IMAGE))
            wait()
            require(not q("query-status")["running"], "unfenced")
            for i in range(1, 5):
                transact(vm, 1, i, str(17 * i).encode())
            transport("send", "ask-5", [5])
            r["checkpoint"] = r["states"][:]
            reply = transport("receive", "reply-5", seconds=180)
            # Bring the isolated standby forward before routing any outside effect.
            q("cont")
            step(5)
            require(r["states"][-1] == reply, "divergent execution")
            q("stop")
            transact(vm, 1, 5, b"85")
            if FAST:
                active.serve(r, vm, q, step)
                return
            began = time.monotonic_ns()
            transport("send", "ask-6", [6])
            try:
                transport("receive", "reply-6", seconds=20)
            except TimeoutError:
                r["missing"] = True
            else:
                raise RuntimeError("unexpected primary answer")
            t = time.monotonic_ns()
            q("cont")
            for i in range(6, 11):
                step(i)
                if i == 6:
                    r["resume_ns"] = time.monotonic_ns() - t
                r["ledger"] = json.loads(transact(vm, 2, i, str(17 * i).encode()))
                if i == 6:
                    r["elapsed_ns"] = time.monotonic_ns() - began
    finally:
        p.kill()
        p.wait()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        a, b = [json.loads(Path(f).read_text()) for f in sys.argv[1:]]
        if FAST:
            print(active.audit(a, b))
            sys.exit(0)
        audit(a, b)

        print("Resume to reply ms", b["resume_ns"] / 1e6)
    else:
        role = os.environ["ROLE"]
        record = {"boot": BOOT.read_text().strip(), "states": []}
        try:
            run(record, role == "source")
        finally:
            Path(role + ".json").write_text(json.dumps(record))
