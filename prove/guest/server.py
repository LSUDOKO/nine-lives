# Runs in the machine whose monitor is killed. It does three things that show a
# machine that lost anything: it counts, it writes and reads its disk, and it
# answers one TCP connection.
import hashlib, json, mmap, os, random, socket, threading, time, zlib

BLOCK, BLOCKS = 256 << 10, 192
state = dict(steps=0, chain=b"nine lives".hex(), writes=0, reads=0, wrong=0, errors=[], gaps=[])
born = time.monotonic()


def count():
    chain, steps = b"nine lives", 0
    while True:
        for _ in range(500):
            chain = hashlib.sha256(chain).digest()
        steps += 500
        state["both"] = (steps, chain.hex())
        time.sleep(0.01)


def disk():
    # Around the page cache both ways: what is compared was on the disk.
    path = "/var/tmp/blocks"
    file = os.open(path, os.O_RDWR | os.O_CREAT | os.O_DIRECT, 0o600)
    buffer, known = mmap.mmap(-1, BLOCK), {}
    while True:
        try:
            at = random.randrange(BLOCKS)
            data = random.randbytes(BLOCK)
            buffer[:] = data
            if os.pwritev(file, [buffer], at * BLOCK) != BLOCK:
                raise OSError("a short write")
            os.fdatasync(file)
            known[at] = zlib.crc32(data)
            state["writes"] += 1
            at = random.choice(list(known))
            if os.preadv(file, [buffer], at * BLOCK) != BLOCK:
                raise OSError("a short read")
            state["reads"] += 1
            state["wrong"] += zlib.crc32(buffer[:]) != known[at]
        except OSError as error:
            state["errors"].append(str(error))
            time.sleep(0.1)


def serve(connection):
    connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    answered = 0
    for line in connection.makefile("r"):
        answered += 1
        if line == "all\n":
            boot = open("/proc/sys/kernel/random/boot_id").read().strip()
            answer = json.dumps(dict(state, boot=boot, up=time.monotonic() - born, answered=answered))
        else:
            answer = f"{line.strip()} {answered}"
        connection.sendall(answer.encode() + b"\n")


def clock():
    # What a thread that does nothing but look at the clock sees of a standstill.
    before = time.monotonic()
    while True:
        time.sleep(0.0005)
        now = time.monotonic()
        if now - before > 0.005:
            state["gaps"].append([round((now - born) * 1000, 1), round((now - before) * 1000, 2)])
        before = now


for work in (count, disk, clock):
    threading.Thread(target=work, daemon=True).start()
listener = socket.create_server(("0.0.0.0", 7000))
while True:
    connection, _ = listener.accept()
    threading.Thread(target=serve, args=(connection,), daemon=True).start()
