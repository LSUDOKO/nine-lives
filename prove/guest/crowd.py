# Asks many machines at once, each over one TCP connection that stays open for
# the whole run. Each answer has to be the next one. It ends when /tmp/enough is there.
import json, os, socket, sys, threading, time

said = {}


def ask(server):
    asked, slowest, first, last, broken = 0, 0, None, None, None
    try:
        connection = socket.create_connection((server, 7000), 30)
        connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        answers = connection.makefile("r")
        while not os.path.exists("/tmp/enough"):
            asked += 1
            began = time.monotonic()
            connection.sendall(f"{asked}\n".encode())
            last = json.loads(answers.readline())
            slowest = max(slowest, time.monotonic() - began)
            first = first or last
            if last[:2] != [str(asked), asked]:
                broken = f"asked {asked}, answered {last[:2]}"
                break
            time.sleep(0.1)
    except (OSError, ValueError) as error:
        broken = f"question {asked}: {error!r}"
    said[server] = dict(asked=asked, slowest_ms=round(slowest * 1000, 1), broken=broken, same_boot=bool(last) and first[4] == last[4], steps=last and last[2], chain=last and last[3])


threads = [threading.Thread(target=ask, args=(server,)) for server in sys.argv[1:]]
for thread in threads:
    thread.start()
for thread in threads:
    thread.join()
with open("/var/tmp/said.new", "w") as file:
    json.dump(said, file)
os.rename("/var/tmp/said.new", "/var/tmp/said")
