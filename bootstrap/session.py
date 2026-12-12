"""Local, explicitly paired NextSetup controller. No Docker socket in the UI container."""
import fcntl
import hmac
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = Path(__file__).resolve().parents[1]
SETUP_COMPOSE = ROOT / "bootstrap" / "compose.yaml"
PLAN = {"profile": "default", "domain": "example.test", "confirm": True}
STAGE1_NETWORK = "10.203.242.0/24"

def environment():
    return {k:v for k,v in os.environ.items() if not k.startswith(("NEXTLIFE_", "COMPOSE_"))
            and k not in {"DOCKER_HOST", "DOCKER_CONTEXT", "DOCKER_API_VERSION", "BASH_ENV", "ENV"}}

def command(args, env, **kwargs):
    return subprocess.run(args, env=env, cwd=ROOT, check=True, **kwargs)

def require_local_docker(env):
    context = command(["docker", "context", "show"], env, capture_output=True, text=True).stdout.strip()
    endpoint = command(["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}", context],
                       env, capture_output=True, text=True).stdout.strip()
    if not endpoint.startswith("unix:///") or not stat.S_ISSOCK(Path(endpoint[7:]).stat().st_mode):
        raise RuntimeError("Yalnızca yerel Unix soketli Docker destekleniyor.")
    env["DOCKER_CONTEXT"] = context
    env["COMPOSE_DISABLE_ENV_FILE"] = "1"

class Installation:
    def __init__(self, run_pilot):
        self._run_pilot = run_pilot
        self._state = "waiting"
        self._lock = threading.Lock()

    def state(self):
        with self._lock:
            return self._state

    def start(self, selection):
        if not isinstance(selection, dict) or set(selection) != set(PLAN) or selection["confirm"] is not True or selection != PLAN:
            return 422
        with self._lock:
            if self._state != "waiting":
                return 409
            self._state = "working"
        threading.Thread(target=self._work, daemon=True).start()
        return 202

    def _work(self):
        try:
            self._run_pilot()
        except Exception:
            state = "failed"
        else:
            state = "ready"
        with self._lock:
            self._state = state

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def respond(self, status, value, content_type="application/json"):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def _host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def _paired(self):
        token = self.headers.get("Authorization", "")
        return token.isascii() and hmac.compare_digest(token, "Bearer " + self.server.secret)

    def do_GET(self):
        if not self._host():
            self.respond(403, {})
            return
        files = {"/": ("session.html", "text/html; charset=utf-8"),
                 "/session.js": ("session.js", "text/javascript; charset=utf-8")}
        if self.path in files:
            name, mime = files[self.path]
            self.respond(200, (ROOT / "bootstrap" / name).read_bytes(), mime)
        elif self.path == "/api/status" and self._paired():
            self.respond(200, {"state": self.server.installation.state()})
        else:
            self.respond(404, {})

    def do_POST(self):
        origin = f"http://127.0.0.1:{self.server.server_port}"
        if not self._host() or self.headers.get("Origin") != origin or not self._paired():
            self.respond(403, {})
            return
        if self.path != "/api/start":
            self.respond(404, {})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 256 or self.headers.get_content_type() != "application/json":
                raise ValueError
            selection = json.loads(self.rfile.read(length))
        except (ValueError, UnicodeError):
            self.respond(400, {})
            return
        self.respond(self.server.installation.start(selection), {"state": self.server.installation.state()})

def main():
    for name in ("docker", "openssl", "bash", "curl", "python3"):
        if not shutil.which(name):
            raise SystemExit(f"Gerekli program bulunamadı: {name}")
    # Serialize sessions for this host user. This is not a system-wide installer.
    lock_path = Path.home() / ".nextsetup-paired.lock"
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_NOFOLLOW | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("Bir NextSetup oturumu zaten çalışıyor.") from None
    env = environment()
    require_local_docker(env)
    # Nothing existing is adopted, replaced, or stopped by this session.
    bootstrap_project = "test-nextsetup-local-" + secrets.token_hex(6)
    owner = command(["docker", "ps", "-aq", "--filter", f"label=com.docker.compose.project={bootstrap_project}"],
                    env, capture_output=True, text=True).stdout.strip()
    if owner:
        raise SystemExit("Bu makinede başka bir NextSetup oturumu var. Onu bu komut değiştirmez.")
    compose = ["docker", "compose", "-f", str(SETUP_COMPOSE), "-p", bootstrap_project]
    command(compose + ["up", "-d", "--no-build"], env, timeout=180)
    owner = command(compose + ["ps", "-q", "setup"], env, capture_output=True, text=True).stdout.strip()
    if not owner or "\n" in owner:
        raise SystemExit("Bu oturumun NextSetup konteyneri doğrulanamadı.")
    pilot_project = "test-nextlife-session-" + secrets.token_hex(6)
    directory = Path(tempfile.mkdtemp(prefix="nextsetup-paired-"))
    os.chmod(directory, 0o700)
    def run_pilot():
        cert, key, state = (directory / x for x in ("cert.pem", "key.pem", "state"))
        with (directory / "run.log").open("w") as log:
            command(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
                     "-keyout",str(key),"-out",str(cert),"-subj","/CN=nextlife.example.test",
                     "-addext","subjectAltName=DNS:nextlife.example.test,DNS:nextid.example.test"],
                     env, stdout=log, stderr=log, timeout=20, umask=0o077)
            command(["bash","scripts/setup.sh","--profile","default","--non-interactive","--domain",
                     "example.test","--test","--with-stage1","--network-cidr",STAGE1_NETWORK,
                     "--test-project",pilot_project,"--listen-ip","127.0.0.1","--state",str(state),
                     "--ca-file",str(cert),"--cert",str(cert),"--key",str(key)],
                     env, stdout=log, stderr=log, timeout=600, umask=0o077)
        current = command(compose + ["ps","-q","setup"], env, capture_output=True, text=True).stdout.strip()
        if current == owner:
            command(["docker","stop",owner], env, timeout=30, capture_output=True)
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.secret = secrets.token_urlsafe(32)
        server.installation = Installation(run_pilot)
        print(f"Kurulum onayı: http://127.0.0.1:{server.server_port}/#{server.secret}", flush=True)
        print(f"Bu bağlantıyı paylaşmayın. Yerel test günlüğü: {directory / 'run.log'}", flush=True)
        server.serve_forever()

if __name__ == "__main__":
    main()
