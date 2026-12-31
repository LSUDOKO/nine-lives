import socket
import unittest
from unittest.mock import patch, Mock

from benchmarks.roundtrip import plan, verify
from benchmarks.roundtrip_guest import service_mode
from benchmarks.service_delay import analyze


class Service(unittest.TestCase):
    def test_restore_scheduling_and_nagle(self):
        conn = Mock()
        with patch("os.sched_setaffinity") as affinity:
            for mode in ("isolated", "default", "nodelay"):
                service_mode(conn, mode, [11, 12, 13])
                affinity.assert_called_with(0, {0} if mode == "isolated" else set(range(4)))
                conn.setsockopt.assert_called_with(socket.IPPROTO_TCP, socket.TCP_NODELAY, int(mode != "default"))
            with self.assertRaises(ValueError):
                service_mode(conn, "unknown", [11, 12, 13])

    def test_attribution_uses_the_same_request(self):
        data = dict(server="s", observer="c", heavy=True, hints="service", start=[1]*3,
                    builds=["a", "b"], rows=[])
        build = 0
        for i, (action, mode) in enumerate(plan(True, "service")):
            build ^= int(action == "renew")
            samples = [[n*20_000_000, 1_000_000] for n in range(51)]
            samples[-1][1] = 101_000_000
            data["rows"].append(dict(index=i, life=i+2, build=build, action=action, mode=mode,
                identity=["token", "boot", 32768], pause_us=20000, progress=[i+2]*3,
                prefault_bytes=128<<20, last=1+51*(i+1), samples=samples, period_ns=20_000_000,
                confirmed_ns=20_000_000, end_ns=1_200_000_000, server_retrans_start=0,
                client_retrans=0, service=[[500000, 10000, 0]]*50+[[90000000, 10000, 1]]))
        for g in analyze(data).values():
            self.assertEqual(g["peak"]["scan_ms"], 90)
            self.assertEqual(g["server_retrans"], 10)
            self.assertEqual(g["late"], 10)
        row = data["rows"][0]
        for bad in (dict(service=[]), dict(client_retrans=-1), dict(server_retrans_start=1),
                    dict(prefault_bytes=4096)):
            with self.assertRaises(ValueError):
                verify(dict(data, rows=[dict(row, **bad), *data["rows"][1:]]))
