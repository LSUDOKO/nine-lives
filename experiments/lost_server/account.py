# The machine that outlives its server. Each question "N" on port 7000 is
# written to a file that is synced and, every tenth, to an SQLite database;
# the answer is the next number of a count kept only in memory, and a hash over
# every question so far.
import hashlib, json, os, socketserver, sqlite3, sys, threading, time

file = os.open("/var/account", os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_DSYNC, 0o600)
base = sqlite3.connect("/var/account.db", check_same_thread=False, isolation_level=None)
base.execute("PRAGMA synchronous=FULL")
base.execute("CREATE TABLE IF NOT EXISTS said (count INTEGER PRIMARY KEY, hash TEXT)")
turn, count, chain = threading.Lock(), 0, hashlib.sha256()
started = time.time()
ballast = bytearray(int(sys.argv[1]) << 20 if len(sys.argv) > 1 else 0)


def spin():
    # Memory that is written all the time, whoever asks.
    at = 0
    while ballast:
        for _ in range(64):
            at = (at + 4096 * 97) % len(ballast)
            ballast[at] = (ballast[at] + 1) & 255
        time.sleep(0.001)


class Asked(socketserver.StreamRequestHandler):
    disable_nagle_algorithm = True

    def handle(self):
        global count
        for line in self.rfile:
            word = line.decode().strip()
            with turn:
                if word == "all":
                    lines = open("/var/account").read().split("\n")[:-1]
                    rows = base.execute("SELECT count, hash FROM said ORDER BY count").fetchall()
                    said = dict(count=count, chain=chain.hexdigest(), lines=len(lines), last=lines[-1] if lines else None,
                                gaps=sum(int(line.split()[0]) != n + 1 for n, line in enumerate(lines)),
                                rows=len(rows), last_row=rows[-1] if rows else None,
                                integrity=base.execute("PRAGMA integrity_check").fetchone()[0],
                                boot=open("/proc/sys/kernel/random/boot_id").read().strip(), pid=os.getpid(),
                                started=started, now=time.time(), up=time.monotonic())
                    self.wfile.write(json.dumps(said).encode() + b"\n")
                    continue
                count += 1
                chain.update(word.encode() + b"\n")
                os.write(file, f"{count} {word} {chain.hexdigest()}\n".encode())
                if count % 10 == 0:
                    base.execute("INSERT OR REPLACE INTO said VALUES (?, ?)", (count, chain.hexdigest()))
                self.wfile.write(f"{count} {chain.hexdigest()}\n".encode())


class Server(socketserver.ThreadingTCPServer):
    daemon_threads = allow_reuse_address = True


threading.Thread(target=spin, daemon=True).start()
Server(("", 7000), Asked).serve_forever()
