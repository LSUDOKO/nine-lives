import socket
import unittest
from concurrent.futures import ThreadPoolExecutor

from experiments.tcp_guard import bridge


class ByteGuard(unittest.TestCase):
    def setUp(self):
        pairs = [socket.socketpair() for _ in range(3)]
        for left, right in pairs:
            self.addCleanup(right.close)
            left.settimeout(2)
        self.client, self.primary, self.replica = [x[0] for x in pairs]
        pool = ThreadPoolExecutor(max_workers=1)
        self.addCleanup(pool.shutdown)
        for left, _ in pairs:
            self.addCleanup(left.close)
        self.stats = pool.submit(bridge, *(x[1] for x in pairs), 0.2)

    def test_half_close_and_partial_primary(self):
        self.client.sendall(b"\0payload\xff")
        self.client.shutdown(socket.SHUT_WR)
        for sock in self.replica, self.primary:
            self.assertEqual(sock.recv(9, socket.MSG_WAITALL), b"\0payload\xff")
            self.assertEqual(sock.recv(1), b"")
        self.primary.sendall(b"ab")
        self.primary.shutdown(socket.SHUT_WR)
        self.replica.sendall(b"abcdef")
        self.replica.shutdown(socket.SHUT_WR)
        self.assertEqual(self.client.makefile("rb").read(), b"abcdef")
        self.assertEqual(self.stats.result(timeout=2)["compared"], 2)

    def test_mismatch_not_released(self):
        self.replica.sendall(b"A")
        self.primary.sendall(b"B")
        with self.assertRaisesRegex(ValueError, "different"):
            self.stats.result(timeout=2)
        self.assertEqual(self.client.recv(1), b"")

    def test_timeout_excludes_late_primary(self):
        self.replica.sendall(b"one")
        self.assertEqual(self.client.recv(3), b"one")
        self.assertEqual(self.primary.recv(1), b"")
        self.replica.sendall(b"two")
        self.replica.shutdown(socket.SHUT_WR)
        self.assertEqual(self.client.recv(3), b"two")
        self.assertEqual(self.stats.result(timeout=2)["fence"], 0)

    def test_silent_replica(self):
        self.primary.sendall(b"unsupported")
        self.replica.shutdown(socket.SHUT_WR)
        self.assertEqual(self.client.recv(1), b"")
        self.assertEqual(self.stats.result(timeout=2)["sent"], 0)
