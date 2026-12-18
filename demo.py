"""One ephemeral, loopback-only fictional exercise. No file or network inputs."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sys

from seed import Library

ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, media="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", media + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address:
            return self.reply(b"{}", status=403)
        if self.path == "/state":
            return self.reply(json.dumps(self.server.library.state()).encode())
        if self.path not in ASSETS:
            return self.reply(b"{}", status=404)
        file, media = ASSETS[self.path]
        self.reply((Path(__file__).parent / "demo" / file).read_bytes(), media)

    def do_POST(self):
        if (self.path != "/act" or self.headers.get("Host") != self.server.address
                or self.headers.get("Origin") != "http://" + self.server.address
                or self.headers.get("Content-Type") != "application/json"):
            return self.reply(b"{}", status=403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size < 256:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if data["name"] == "reset":
                self.server.library = Library()
                state = self.server.library.state()
            else:
                state = self.server.library.act(data["name"], data["direction"])
        except (KeyError, TypeError, ValueError):
            return self.reply(b"{}", status=400)
        self.reply(json.dumps(state).encode())


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 0), Handler) as server:
        server.library = Library()
        server.address = "127.0.0.1:" + str(server.server_port)
        print(f"Open http://{server.address}/ in one tab. Press Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
