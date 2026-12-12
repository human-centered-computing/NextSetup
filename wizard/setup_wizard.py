"""Local NextLife setup UI. Only runs read-only Docker preflight commands."""
import argparse
import json
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
DEFAULT_DOMAIN = "muratdelen.com"
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
PROFILES = {
    "default": ("NextLife Default", DEFAULT_DOMAIN),
    "harran": ("Harran", "harran.edu.tr"),
    "sanliurfa": ("Şanlıurfa Belediyesi", "sanliurfa.bel.tr"),
}

def resolve(profile, supplied):
    if profile not in PROFILES:
        raise ValueError("Geçerli bir profil seçin.")
    label, default = PROFILES[profile]
    if profile != "default" and supplied.strip():
        raise ValueError("Kurum alan adı profilden alınır.")
    domain = supplied.strip().lower() or default
    labels = domain.split(".")
    if len(domain) > 253 or len(labels) < 2 or not all(map(LABEL.fullmatch, labels)) or labels[-1].isdigit():
        raise ValueError("Alan adını ornek.com biçiminde girin.")
    return label, domain

def check_docker():
    try:
        engine = subprocess.run(
            ["docker", "version", "--format", "{{.Server.Os}}/{{.Server.Arch}}"],
            check=True, capture_output=True, text=True, timeout=8
        ).stdout.strip()
        compose = subprocess.run(["docker", "compose", "version", "--short"], check=True, capture_output=True, text=True, timeout=8).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return False, "Docker motoru veya Compose yanıt vermedi."
    if engine not in {"linux/amd64", "linux/x86_64"} or not re.fullmatch(r"v?(?:[2-9]|[1-9][0-9]+)\.[0-9]+(?:\.[0-9]+)?(?:[-+][a-zA-Z0-9.+-]+)?", compose):
        return False, "Bu pilot, Linux amd64 Docker motoru ve güncel Docker Compose eklentisi gerektiriyor."
    return True, "Docker ve Compose hazır."

class Wizard(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def trusted_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def reply(self, status, body, mime="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        files = {"/": ("index.html", "text/html; charset=utf-8"), "/setup.js": ("setup.js", "text/javascript"), "/setup.css": ("setup.css", "text/css")}
        if self.trusted_host() and self.path in files:
            name, mime = files[self.path]
            self.reply(200, (ROOT / name).read_bytes(), mime)
        else:
            self.reply(404, {"error": "Sayfa bulunamadı."})

    def do_POST(self):
        if not self.trusted_host() or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}":
            self.reply(403, {"error": "Yalnızca yerel Setup ekranından doğrulayın."})
            return
        if self.path != "/api/verify":
            self.reply(404, {"error": "İşlem bulunamadı."})
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 1024 or self.headers.get_content_type() != "application/json":
                raise ValueError
            data = json.loads(self.rfile.read(n))
            profile, supplied = data["profile"], data.get("domain", "")
            if not isinstance(profile, str) or not isinstance(supplied, str):
                raise ValueError
            label, domain = resolve(profile, supplied)
        except (KeyError, TypeError, ValueError):
            self.reply(400, {"error": "Profil veya alan adı geçersiz."})
            return
        ready, docker_status = check_docker()
        self.reply(200, {"profile": profile, "label": label, "domain": domain, "dockerReady": ready,
                         "dockerStatus": docker_status, "pilotAvailable": ready and profile == "default",
                         "fullReady": False})

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18620)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Wizard)
    print(f"NextLife Setup: http://127.0.0.1:{server.server_port}/", flush=True)
    server.serve_forever()
