# A server that serves chain.pem, and one client that trusts ca.pem and nothing else.
import http.server, ssl, sys, threading, urllib.request, socket
d = sys.argv[1]
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"hello")
    def log_message(self, *a): pass
class Srv(http.server.ThreadingHTTPServer):
    def handle_error(self, *a): pass
s = Srv(("127.0.0.1", 0), H)
c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(d + "/chain.pem", d + "/key.pem")
s.socket = c.wrap_socket(s.socket, server_side=True)
threading.Thread(target=s.serve_forever, daemon=True).start()
real = socket.getaddrinfo
socket.getaddrinfo = lambda h, *a, **k: real("127.0.0.1" if h == "app.example.com" else h, *a, **k)
who = "Python %d.%d" % sys.version_info[:2]
try:
    print(who + ":", urllib.request.urlopen(f"https://app.example.com:{s.server_port}/", context=ssl.create_default_context(cafile=d + "/ca.pem")).status)
except Exception as e:
    print(who + ":", e)
