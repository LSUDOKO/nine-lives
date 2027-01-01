"""Run in two disposable guests. One WebSocket, one upstream Redis connection."""

import json
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, "/tmp/ws.zip")
from websockets.sync.client import connect
from websockets.sync.server import serve


def gateway(ws):
    with socket.create_connection((sys.argv[1], 6379), 10) as db:
        stream = db.makefile("rb")

        def command(query):
            db.sendall(query.encode() + b"\r\n")
            reply = stream.readline()
            if reply.startswith(b"$"):
                return stream.read(int(reply[1:]) + 2)[:-2].decode()
            if reply.startswith(b":"):
                return int(reply[1:])
            raise RuntimeError(reply)

        for payload in ws:
            seq = int(payload)
            key = command(f"XADD orders {seq}-0 amount {17 * seq}")
            ws.send(json.dumps([str(ws.id), command("CLIENT ID"), key]))


def client():
    with connect("ws://" + sys.argv[1] + ":7000", proxy=None) as ws:
        for seq in range(1, 6):
            ws.send(str(seq))
            print(ws.recv(timeout=10), flush=True)
            if seq < 5:
                Path(f"/tmp/ready{seq}").touch()
                while not Path(f"/tmp/go{seq}").exists():
                    time.sleep(0.02)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        client()
    else:
        with serve(gateway, "0.0.0.0", 7000) as server:
            Path("/tmp/listening").touch()
            server.serve_forever()
