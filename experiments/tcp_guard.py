"""Single-session TCP byte gate for deterministic, isolated services."""

import argparse
import json
import socket
import threading
from contextlib import ExitStack, suppress


def shutdown(sock, how=socket.SHUT_RDWR):
    with suppress(OSError):
        sock.shutdown(how)


def bridge(client, primary, replica, timeout):
    """Mirror inbound bytes. Only a replica-backed output prefix may reach the client."""
    if timeout <= 0:
        raise ValueError("positive deadline required")
    primary.settimeout(timeout)
    for sock in (client, primary, replica):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    authority = threading.Lock()
    report = {"sent": 0, "compared": 0, "fence": None}
    failed = threading.Event()

    def fence():
        with authority:
            if report["fence"] is None:
                report["fence"] = report["sent"]
                shutdown(primary)

    def upload():
        try:
            while chunk := client.recv(16384):
                replica.sendall(chunk)
                if report["fence"] is None:
                    try:
                        primary.sendall(chunk)
                    except (ConnectionError, TimeoutError):
                        fence()
            shutdown(replica, socket.SHUT_WR)
            shutdown(primary, socket.SHUT_WR)
        except OSError:
            failed.set()
            shutdown(replica)
            shutdown(primary)

    writer = threading.Thread(target=upload)
    writer.start()
    try:
        while chunk := replica.recv(16384):
            offset = 0
            while offset < len(chunk) and report["fence"] is None:
                try:
                    part = primary.recv(len(chunk) - offset)
                except (ConnectionError, TimeoutError):
                    part = b""
                if not part:
                    fence()
                    break
                if part != chunk[offset : offset + len(part)]:
                    raise ValueError("different backend bytes")
                offset += len(part)
            with authority:
                report["compared"] += offset
                client.sendall(chunk)
                report["sent"] += len(chunk)
        if failed.is_set():
            raise ConnectionError("input stream lost")
        return report
    finally:
        shutdown(client)
        shutdown(primary)
        shutdown(replica)
        writer.join()


def endpoint(value):
    host, port = value.rsplit(":", 1)
    return host, int(port)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--listen", type=endpoint, default=("127.0.0.1", 9000))
    p.add_argument("--primary", type=endpoint, required=True)
    p.add_argument("--replica", type=endpoint, required=True)
    p.add_argument("--timeout", type=float, default=1)
    p.add_argument(
        "--preconnect",
        action="store_true",
        help="Open both private service sockets before advertising the listener",
    )
    args = p.parse_args()
    with ExitStack() as stack:

        def backends():
            a = stack.enter_context(socket.create_connection(args.primary, timeout=10))
            b = stack.enter_context(socket.create_connection(args.replica, timeout=10))
            b.settimeout(None)
            return a, b

        if args.preconnect:
            a, b = backends()
        listener = stack.enter_context(socket.create_server(args.listen))
        incoming = stack.enter_context(listener.accept()[0])
        if not args.preconnect:
            a, b = backends()
        print(json.dumps(bridge(incoming, a, b, args.timeout)), flush=True)
