# Runs in each of many machines: it counts by a chain of hashes, and says over
# TCP how far it is. It leaves the disk alone: there may be hundreds of it.
import hashlib, json, socket, threading, time

state = [0, b"nine lives"]


def count():
    while True:
        steps, chain = state
        for _ in range(50):
            chain = hashlib.sha256(chain).digest()
        state[:] = steps + 50, chain
        time.sleep(0.01)


def serve(connection):
    connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    answered = 0
    for line in connection.makefile("r"):
        answered += 1
        steps, chain = state[:]
        boot = open("/proc/sys/kernel/random/boot_id").read().strip()
        connection.sendall(json.dumps([line.strip(), answered, steps, chain.hex(), boot]).encode() + b"\n")


threading.Thread(target=count, daemon=True).start()
listener = socket.create_server(("0.0.0.0", 7000))
while True:
    threading.Thread(target=serve, args=(listener.accept()[0],), daemon=True).start()
