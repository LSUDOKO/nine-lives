"""Serialize one TCP stream across a rolling change of replica membership."""

import hashlib
import json
import socket
import struct
import sys


def check(ok):
    if not ok:
        raise RuntimeError("replica mismatch")


class Node:
    def __init__(self, ip):
        self.s = socket.create_connection((ip, 7000), 10)
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.reader = self.s.makefile("rb")

    def ask(self, *args):
        self.s.sendall(json.dumps(args).encode() + b"\n")
        return json.loads(self.reader.readline())

    def close(self):
        self.reader.close()
        self.s.close()


def event(*args):
    print(json.dumps(args), flush=True)
    return json.loads(input())


def run():
    a, b = map(Node, sys.argv[1:3])
    initial = a.ask("state")
    check(initial == b.ask("state") and initial[2:4] == [1, 0])
    history = []
    with socket.create_server(("0.0.0.0", 8000)) as listener:
        event("open", initial)
        client, _ = listener.accept()
        with client, client.makefile("rb") as inp:
            client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            for i in range(1, 301):
                seq, value = struct.unpack("!II", inp.read(8))
                check(seq == i)
                history.append([i, value])
                cut = False
                if a:
                    try:
                        a.s.settimeout(0.5)
                        x = a.ask("put", i, value)
                    except (TimeoutError, ConnectionError):
                        cut = True
                if cut:
                    event("cut", i)
                    a.close()
                    a = None
                answer = b.ask("put", i, value)
                if a:
                    check(answer == x)
                check(answer == [i, sum(v for _, v in history)])
                client.sendall(struct.pack("!IQ", *answer))
                if cut:
                    saved = b.ask("state")
                    check(
                        saved[3] == i
                        and saved[4]
                        == hashlib.sha256(json.dumps(history).encode()).hexdigest()
                    )
                    b.close()
                    ip = event("checkpoint", saved)
                    b = Node(ip)
                    check(b.ask("state")[:5] == saved[:5])
                    backlog = []
                if not a:
                    if not cut:
                        backlog.append([i, value])
                    if len(backlog) == 32:
                        clone = Node(event("join", i))
                        old = clone.ask("state")
                        check(old[:5] == saved[:5])
                        if old[2] == 1:
                            check(clone.ask("bad") == old)
                            changed = clone.ask("upgrade")
                            check(changed == old[:2] + [2] + old[3:])
                        for k, v in backlog:
                            check(
                                clone.ask("put", k, v)
                                == [k, sum(n for _, n in history[:k])]
                            )
                        left, right = b.ask("state"), clone.ask("state")
                        check(
                            left[:2] == right[:2]
                            and left[3:5] == right[3:5]
                            and right[2] == 2
                        )
                        check(clone.ask("ledger") == b.ask("ledger") == ["ok", history])
                        event("verified", old, left, right)
                        a, b = b, clone
            check(a.ask("ledger") == b.ask("ledger") == ["ok", history])
            event("done", history, a.ask("state"), b.ask("state"))


if __name__ == "__main__":
    run()
