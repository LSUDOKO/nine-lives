import json
import socket
import threading
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmarks.roundtrip import scheduled, verify, plan
from benchmarks.roundtrip_guest import fixed_window


class Fixed(unittest.TestCase):
    def test_sender_continues_while_replies_are_held(self):
        identity = ["token", "boot", 32768]
        with socket.create_server(("127.0.0.1", 0)) as listener:
            def serve():
                with listener.accept()[0] as conn, conn.makefile("rb") as requests:
                    pending = []
                    for line in requests:
                        seq = int(line)
                        pending.append(json.dumps([seq, *identity]).encode() + b"\n")
                        if seq >= 5:
                            conn.sendall(b"".join(pending))
                            pending.clear()

            worker = threading.Thread(target=serve, daemon=True)
            worker.start()
            with socket.create_connection(listener.getsockname(), 3) as conn, conn.makefile("rb") as replies:
                with TemporaryDirectory() as tmp:
                    flag = Path(tmp) / "confirmed"
                    def confirm():
                        # Even an immediate confirmation must follow a send.
                        flag.touch(exist_ok=False)
                    row = fixed_window(conn, replies, identity, 1, flag, ready=confirm)
                    self.assertLess(row["samples"][0][0], row["confirmed_ns"])
            worker.join(2)
            self.assertFalse(worker.is_alive())
            self.assertGreaterEqual(scheduled(row)[2], 4)
            self.assertEqual(row["last"], 1 + len(row["samples"]))

    def test_deadline_includes_dispatch_lag(self):
        rows = []
        build = 0
        for i, (action, mode) in enumerate(plan()):
            build ^= int(action == "renew")
            samples = [[j*20_000_000 + 1_000_000, 99_000_000] for j in range(51)]
            rows.append(dict(index=i, life=i+2, build=build, action=action, mode=mode,
                             identity=["token", "boot", 32768], pause_us=15000,
                             prefault_bytes=0 if mode == "demand" else 4096,
                             last=1+51*(i+1), samples=samples, period_ns=20_000_000,
                             confirmed_ns=20_000_000, end_ns=1_100_000_000))
        report = dict(server="s", observer="o", builds=["a", "b"], rows=rows)
        for result in verify(report).values():
            self.assertEqual((result["late"], result["max_inflight"], result["worst_ms"]), (510, 5, 100))
        for key, value in dict(period_ns=0, end_ns=1_050_000_000, confirmed_ns=21_000_000).items():
            with self.assertRaises(ValueError):
                verify(dict(report, rows=[dict(rows[0], **{key: value}), *rows[1:]]))
        for bad in ([19_000_000, 1], [21_000_000, 1]):
            rows[0]["samples"][1] = bad
            with self.assertRaises(ValueError):
                verify(report)
