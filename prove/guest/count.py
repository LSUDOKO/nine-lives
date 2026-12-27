# Runs in the machine whose monitor dies at the places that a proof names. Each
# processor does things to the counting device, one after the other, and looks
# whether each was done once: a write adds one to a count, and a read takes a
# ticket. Its port and the ports' use are said in patches/0011.
import json, os, sys, time

PORT, EACH, SAID = 0x5C0, 32, "/tmp/counts"


def work(at):
    os.sched_setaffinity(0, [at])
    ports = os.open("/dev/port", os.O_RDWR)
    count, ticket = os.pread(ports, 1, PORT + at)[0], os.pread(ports, 1, PORT + EACH + at)[0]
    did, wrong, said = 0, [], 0
    while True:
        os.pwrite(ports, b"\1", PORT + at)
        count += 1
        if (is_now := os.pread(ports, 1, PORT + at)[0]) != count & 255:
            wrong.append(["write", did, (is_now - count + 128) % 256 - 128])
            count = is_now
        ticket += 1
        if (is_now := os.pread(ports, 1, PORT + EACH + at)[0]) != ticket & 255:
            wrong.append(["read", did, (is_now - ticket + 128) % 256 - 128])
            ticket = is_now
        did += 1
        if time.monotonic() > said + 0.2:
            said = time.monotonic()
            with open(f"{SAID}.{at}.new", "w") as file:
                json.dump(dict(did=did, wrong=wrong), file)
            os.replace(f"{SAID}.{at}.new", f"{SAID}.{at}")


if not os.path.exists("/dev/port"):
    os.mknod("/dev/port", 0o600 | 0o020000, os.makedev(1, 4))
for at in range(int(sys.argv[1])):
    if os.fork() == 0:
        os.setsid()
        for stream in range(3):
            os.dup2(os.open("/dev/null", os.O_RDWR), stream)
        work(at)
