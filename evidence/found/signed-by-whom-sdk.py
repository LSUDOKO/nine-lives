# Virtax's Python SDK, its own check of why an API refuses TLS, asked of the same server.
import ast, socket, ssl, sys, threading
src = open(sys.argv[2]).read()
fn = next(n for n in ast.parse(src).body if getattr(n, "name", "") == "_certificate")
exec("from __future__ import annotations\n" + ast.get_source_segment(src, fn))
d = sys.argv[1]
c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(d + "/chain.pem", d + "/key.pem")
l = socket.create_server(("127.0.0.1", 0))
def serve():
    a, _ = l.accept()
    try: c.wrap_socket(a, server_side=True).close()
    except OSError: pass
threading.Thread(target=serve, daemon=True).start()
real = socket.create_connection
socket.create_connection = lambda a, **k: real(("127.0.0.1", a[1]), **k)
print("Python %d.%d:" % sys.version_info[:2], _certificate("app.example.com", l.getsockname()[1], open(d + "/ca.pem", "rb").read()))
