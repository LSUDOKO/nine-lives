# A name server at 127.0.0.2 that answers every question with CODE, and one at 127.0.0.3 that answers it with 192.0.2.7.
import socket, struct, sys, threading
code = {"SERVFAIL": 2, "NXDOMAIN": 3, "NOTIMP": 4, "REFUSED": 5}[sys.argv[1]]
def serve(at, code):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind((at, 53))
    while True:
        q, who = s.recvfrom(4096)
        end = q.index(0, 12) + 5
        answers = 0; body = b""
        if code == 0 and q[end-4:end-2] == b"\0\1":
            answers = 1; body = b"\xc0\x0c\0\1\0\1\0\0\0\5\0\4" + bytes([192, 0, 2, 7])
        s.sendto(q[:2] + struct.pack(">HHHHH", 0x8180 | code, 1, answers, 0, 0) + q[12:end] + body, who)
threading.Thread(target=serve, args=("127.0.0.2", code), daemon=True).start()
serve("127.0.0.3", 0)
