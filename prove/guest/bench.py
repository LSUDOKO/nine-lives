# What a machine gets done in a few seconds: small reads and writes of its disk,
# round trips over its net, writes to its console, and plain counting.
import json, mmap, os, random, socket, sys, time

server, seconds = sys.argv[1], float(sys.argv[2])


def rate(work):
    until, count, began = time.perf_counter() + seconds, 0, time.perf_counter()
    while time.perf_counter() < until:
        work()
        count += 1
    return round(count / (time.perf_counter() - began), 1)


size = 64 << 20
file = os.open("/var/tmp/bench", os.O_RDWR | os.O_CREAT | os.O_DIRECT, 0o600)
big, small = mmap.mmap(-1, 1 << 20), mmap.mmap(-1, 4096)
for at in range(0, size, 1 << 20):
    big[:] = random.randbytes(1 << 20)
    os.pwritev(file, [big], at)
os.fsync(file)


def written():
    os.pwritev(file, [small], random.randrange(size >> 12) << 12)
    os.fdatasync(file)


connection = socket.create_connection((server, 7000), 10)
connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
answers = connection.makefile("r")


def asked():
    connection.sendall(b"1\n")
    answers.readline()


print(json.dumps(dict(
    reads=rate(lambda: os.preadv(file, [small], random.randrange(size >> 12) << 12)),
    writes=rate(written),
    round_trips=rate(asked),
    counting=rate(lambda: sum(range(1000))),
)))
