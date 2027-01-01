"""Synthetic CI-only cacheable upstream; never handles real data."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import socket


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/close":
            # Simulate an upstream that drops its connection before headers.
            self.connection.shutdown(socket.SHUT_RDWR)
            self.connection.close()
            return
        code = 404 if self.path.startswith("/missing") else 200
        data = json.dumps({name: self.headers.get(name) for name in (
            "X-Forwarded-For", "X-Real-IP", "X-Forwarded-Host", "X-Forwarded-Port", "Forwarded",
        )}).encode()
        self.send_response(code)
        # Deliberately cacheable: proxy must override on success AND errors.
        self.send_header("Cache-Control", "public, max-age=3600")
        self.send_header("Pragma", "public")
        self.send_header("Expires", "Wed, 21 Oct 2037 07:28:00 GMT")
        self.send_header("Surrogate-Control", "max-age=3600")
        self.send_header("CDN-Cache-Control", "max-age=3600")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        self.send_response(204)
        self.end_headers()


HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
