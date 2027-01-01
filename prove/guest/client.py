# Runs in another machine: one TCP connection for the whole run, a question
# every 2 ms, and each answer has to be the next one. It ends when /tmp/enough is
# there, or else after the seconds given.
import hashlib, json, os, socket, sys, time

server, seconds = sys.argv[1], float(sys.argv[2])
connection = socket.create_connection((server, 7000), 10)
connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
connection.settimeout(20)
answers = connection.makefile("r")


def ask(what):
    connection.sendall(what.encode() + b"\n")
    answer = answers.readline()
    if not answer:
        raise ConnectionError("the machine closed the connection")
    return answer.strip()


def clock():
    # The two servers' clocks differ, and drift. They are ones that nobody sets:
    # a clock of the day may jump in the middle of a run. By how much is told by these:
    # the one that was the least time on its way says it best.
    # What it prints may be late for a while as it begins, so they take two seconds.
    for _ in range(50):
        print(json.dumps({"now": time.monotonic()}), flush=True)
        time.sleep(0.04)


def end(**more):
    clock()
    print(json.dumps(more), flush=True)
    sys.exit()


before, asked, slow, buckets = json.loads(ask("all")), 1, [], {}
began, broken = time.monotonic(), None
print(json.dumps({"began": began}), flush=True)
clock()
try:
    while (now := time.monotonic()) - began < seconds and not os.path.exists("/tmp/enough"):
        asked += 1
        answer = ask(str(asked))
        took = (time.monotonic() - now) * 1000
        if answer != f"{asked} {asked}":
            broken = f"asked {asked}, answered {answer!r}"
            break
        slot = int((now - began) * 10)
        buckets[slot] = max(buckets.get(slot, 0), took)
        if took > 5:
            slow.append([round((now - began) * 1000, 1), round(took, 2)])
        time.sleep(0.002)
    after = json.loads(ask("all"))
except OSError as error:
    end(broken=f"after {time.monotonic() - began:.1f} s: {error}", asked=asked, slow=slow, buckets=buckets, before=before)
steps, chain = after.pop("both")
own = b"nine lives"
for _ in range(steps):
    own = hashlib.sha256(own).digest()
end(broken=broken, asked=asked, slow=slow, buckets=buckets, before=before, after=after, steps=steps, counted=own.hex() == chain)
