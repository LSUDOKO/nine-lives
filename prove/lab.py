"""What the proofs share: machines that work, and what holds them."""
import glob, json, os, subprocess
from pathlib import Path

here = Path(__file__).parent
RUN = "/run/virtax/vmm"


def vx(*words, **more):
    return subprocess.run(["vx", *words], check=True, text=True, stdout=subprocess.PIPE, timeout=300, **more).stdout


def made(*words):
    noun, verb, *rest = words
    return json.loads(vx(noun, verb, "--json", *rest))["id"]


def holders():
    """The monitors that hold a machine: those with a processor of KVM's."""
    found = set()
    for pid in subprocess.run(["pgrep", "-x", "virtax-vmm"], text=True, stdout=subprocess.PIPE).stdout.split():
        try:
            if any("kvm-vcpu" in os.readlink(link) for link in glob.glob(f"/proc/{pid}/fd/*")):
                found.add(int(pid))
        except OSError:
            pass
    return found


def keepers(monitor):
    for path in Path(f"/proc/{monitor}/task").glob("*/children"):
        try:
            yield from (int(one) for one in path.read_text().split() if Path(f"/proc/{one}/comm").read_text().strip() == "virtax-keeper")
        except OSError:
            pass


def lives(machine):
    for path in glob.glob(f"{RUN}/**/*.lives", recursive=True):
        try:
            said = json.loads(Path(path).read_text())
        except (OSError, ValueError):
            continue
        if said["machine"] == machine:
            # The file names the first keeper that the monitor had.
            said["keeper"] = next(iter(keepers(said["monitor"])), said["keeper"])
            return said
    return None


def alive(pid):
    try:
        return open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[0] not in "ZX"
    except OSError:
        return False


def find(within, key):
    if isinstance(within, dict):
        for name, value in within.items():
            if name == key and isinstance(value, str) and value.startswith("10."):
                yield value.split("/")[0]
            yield from find(value, key)
    elif isinstance(within, list):
        for value in within:
            yield from find(value, key)


def pair(name, *shape, **size):
    """A machine that works, its monitor, a machine that asks it, the address to ask at, and their network."""
    network = made("network", "create", "--name", name)
    boot = made("disk", "from-image", "docker.io/library/python:3.13-alpine", "--name", name)
    vx("disk", "wait", boot)
    other = made("disk", "copy", boot, "--name", f"{name}-asks")
    vx("disk", "wait", other)
    before = holders()
    machine = working(name, boot, network, *shape, **size)
    (monitor,) = holders() - before
    asks = made("machine", "create", other, "--name", f"{name}-asks", "--cpus", "1", "--memory", "256M",
                "--net", f"eth0={network}", "--wait", "--", "sleep", "infinity")
    return machine, monitor, asks, address(machine), network


def working(name, disk, network, *shape, cpus=2, memory="512M", program=here / "guest/server.py"):
    return made("machine", "create", disk, "--name", name, "--cpus", str(cpus), "--memory", memory,
                "--net", f"eth0={network}", *shape, "--wait", "--", "python3", "-c", program.read_text())


def address(machine):
    return next(find(json.loads(vx("machine", "get", machine, "--json")), "address"))


def all_of(asks, at):
    """What the working machine at `at` says of itself, asked over the network."""
    code = f"import socket; one = socket.create_connection(('{at}', 7000), 10); one.sendall(b'all\\n'); print(one.makefile().readline())"
    return json.loads(vx("machine", "exec", asks, "--", "python3", "-c", code))
