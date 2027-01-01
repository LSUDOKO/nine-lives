"""Private lab endpoint. Its random identity, counter and deduplication table live only in RAM."""

import json
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer

token = secrets.token_hex(32)
entries = {}


class Queue(BaseHTTPRequestHandler):
    def do_POST(self):
        key, value = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        status = "read"
        if key:
            if key in entries:
                status = "duplicate" if entries[key] == value else "conflict"
            elif key == len(entries) + 1:
                entries[key] = value
                status = "applied"
            else:
                status = "gap"
        payload = json.dumps([token, status, list(entries.items())]).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


HTTPServer(("0.0.0.0", 7000), Queue).serve_forever()
