# The world outside: one TCP connection, never opened again, and each answer
# must be the next number with the hash of every question so far. It writes what
# it has every second, and ends after SECONDS: asker.py HOST PORT SECONDS OUT
import hashlib, json, os, socket, sys, time

host, port, seconds, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
one = socket.create_connection((host, port), 20)
one.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
one.settimeout(20)
answers = one.makefile("r")


def ask(word):
    one.sendall(word.encode() + b"\n")
    answer = answers.readline()
    if not answer:
        raise ConnectionError("the connection was closed")
    return answer


said = dict(asked=0, wrong=0, error=None, gaps=[], waits=[], end=None)
first = json.loads(ask("all"))
said["first"] = first
count, chain = first["count"], hashlib.sha256()
waits, until, told, last = [], time.time() + seconds, 0, time.time()
fresh = first["count"] == 0
try:
    while time.time() < until:
        word = os.urandom(6).hex()
        began = time.time()
        number, digest = ask(word).split()
        now = time.time()
        count += 1
        chain.update(word.encode() + b"\n")
        said["asked"] += 1
        said["wrong"] += int(number) != count or (fresh and digest != chain.hexdigest())
        waits.append(now - began)
        if now - began > 1:
            said["gaps"].append(dict(at=began, seconds=round(now - began, 3)))
        if now - told > 1:
            told = now
            open(out + ".live", "w").write(json.dumps(dict(said, count=count, at=now)))
    said["end"] = json.loads(ask("all"))
except (OSError, ValueError) as error:
    said["error"] = f"{type(error).__name__}: {error}"


def spread(waits):
    waits = sorted(waits)
    return dict(answers=len(waits), **{f"p{p}_ms": round(waits[min(len(waits) * p // 100, len(waits) - 1)] * 1000, 1) for p in (50, 90, 99, 100)}) if waits else None


# The loss is the longest wait: what came before it was answered with a server
# standing by, and what came after by a machine that none stands by with.
lost = waits.index(max(waits)) if waits and max(waits) > 0.5 else len(waits)
said.update(count=count, chain=chain.hexdigest(), local=one.getsockname()[:2], waits=spread(waits), before=spread(waits[:lost]), after=spread(waits[lost + 1:]))
open(out, "w").write(json.dumps(said, indent=1))
print(json.dumps(said))
