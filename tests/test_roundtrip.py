import json
import socket
import threading
import unittest

from benchmarks.roundtrip import plan, verify
from benchmarks.roundtrip_guest import sample, serve


class Roundtrip(unittest.TestCase):
    def test_same_loopback_connection_and_reject_changed_identity(self):
        with socket.create_server(("127.0.0.1", 0)) as listener:
            server = threading.Thread(target=serve, args=(listener, 1), daemon=True)
            server.start()
            with socket.create_connection(listener.getsockname(), 2) as client, client.makefile("rb") as replies:
                client.sendall(b"1\n")
                number, *identity = json.loads(replies.readline())
                self.assertEqual((number, identity[-1]), (1, 256))
                self.assertGreater(sample(client, replies, 2, identity), 0)
                with self.assertRaises(RuntimeError):
                    sample(client, replies, 3, ["different", *identity[1:]])
            server.join(2)
            self.assertFalse(server.is_alive())

    def test_replay_checks_every_window(self):
        rows = []
        build = 0
        for i, (action, mode) in enumerate(plan()):
            build ^= int(action == "renew")
            rows.append(dict(index=i, life=i+2, build=build, action=action, mode=mode,
                             identity=["token", "boot", 32768], pause_us=15000,
                             prefault_bytes=0 if mode == "demand" else 4096,
                             last=1+2*(i+1), samples=[[0, 120000000], [200000000, 12345]],
                             confirmed_ns=150000000, end_ns=1150000000))
        report = dict(server="server", observer="observer", builds=["old", "new"], rows=rows)
        result = verify(report)
        self.assertEqual(len(result), 6)
        for group in result.values():
            self.assertEqual(group["median_peak_ms"], 120)
            self.assertEqual(group["windows_over_100_ms"], 10)
        for key, value in dict(identity=["changed", "boot", 32768], last=400, life=1, build=7,
                               samples=[[0, 0]], end_ns=0, confirmed_ns=0, prefault_bytes=-1).items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(dict(report, rows=[dict(rows[0], **{key: value}), *rows[1:]]))

    def test_reverse_blocks_preserve_every_page_and_run(self):
        from benchmarks.roundtrip import sweep_order, check_order
        import struct
        order = struct.pack("<32768H", *range(0, 65536, 2))
        bitmap = bytes([1, 0]) * 32768
        back = sweep_order(order, "reverse")
        check_order(back, bitmap)
        self.assertEqual(back[:256], order[-256:])
        self.assertEqual(back[-256:], order[:256])
        self.assertEqual(sweep_order(back, "reverse"), order)
        self.assertEqual(sweep_order(order, "forward"), order)
        with self.assertRaises(ValueError):
            sweep_order(order[:-2], "reverse")
        with self.assertRaises(ValueError):
            check_order(back[:256] + back[:-256], bitmap)
        for action in ("kill", "renew"):
            for mode in ("demand", "forward", "reverse"):
                self.assertEqual(plan(True, "sweep").count((action, mode)), 10)
