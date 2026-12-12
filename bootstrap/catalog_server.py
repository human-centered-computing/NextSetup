"""Local container entry point. Profile review only; no Docker control."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from profile_catalog import LOCALES, localized_catalog, public_catalog_snapshot

BASE = Path(__file__).resolve().parent
PORT = 18620

class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, content_type="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        for key, value in {
            "Content-Type": content_type,
            "Content-Length": str(len(data)),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        }.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") not in {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}:
            return self.reply(403, {"error": "LOOPBACK_ONLY"})
        route = urlsplit(self.path)
        assets = {"/": ("catalog.html", "text/html; charset=utf-8"), "/catalog.js": ("catalog.js", "text/javascript; charset=utf-8")}
        if self.path in assets:
            file, mime = assets[self.path]
            return self.reply(200, (BASE / file).read_bytes(), mime)
        if route.path == "/api/profiles":
            query = parse_qs(route.query, keep_blank_values=True)
            values = query.get("locale", ["en"])
            if set(query) - {"locale"} or len(values) != 1 or values[0] not in LOCALES:
                return self.reply(422, {"error": "INVALID_LOCALE"})
            return self.reply(200, localized_catalog(self.server.catalog, values[0]))
        self.reply(404, {"error": "NOT_FOUND"})

if __name__ == "__main__":
    with TemporaryDirectory() as root, ThreadingHTTPServer(("0.0.0.0", PORT), Handler) as server:
        server.catalog = public_catalog_snapshot(Path(root)/"public.json", BASE/"catalog.json")
        server.serve_forever()
