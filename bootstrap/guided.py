"""Paired, local-only installer. Never exposed by the public planner."""
import subprocess
import io
import ipaddress
import json
import os
from pathlib import Path
import secrets
import sys
import argparse
import tempfile
from http.server import HTTPServer
from harran_source import HarranSource, LazyHarranSource, PROFILE as HARRAN
from urllib.parse import urlsplit, parse_qs

from session import ROOT, Handler, command, environment, require_local_docker
from stage_gate import StageGate
from install_progress import InstallProgress
from module_plan import HARRAN_STARTABLE, STARTABLE, plan as reviewed_module_plan, approve as approve_module_plan
from institution_preflight import institution_preflight
from pilot_browser import available as browser_available, open_pilot
from profile_catalog import DEFAULT_DOMAIN, DOMAIN, LOCALES, localized_catalog, public_catalog_snapshot

sys.path.insert(0, str(ROOT / "examples" / "default" / "domain"))
from prepare import prepare, private_network, read_operator
sys.path.insert(0, str(ROOT / "examples" / "institution"))
from resolve import resolve as resolve_institution

class GuidedHandler(Handler):
    def _module_plan(self, target, profile):
        source = getattr(self.server, "harran_source", None)
        ready = (target == "local" and profile == HARRAN and source is not None and
                 (not isinstance(source, LazyHarranSource) or source.available()))
        return reviewed_module_plan(target, profile, harran_available=ready)

    def do_GET(self):
        if not self._host():
            self.respond(403, {})
            return
        assets = {
            "/": ("guided.html", "text/html; charset=utf-8"),
            "/guided.js": ("guided.js", "text/javascript; charset=utf-8"),
            "/remote-linux.js": ("remote-linux.js", "text/javascript; charset=utf-8"),
            "/setup-summary.js": ("setup-summary.js", "text/javascript; charset=utf-8"),
            "/guided-locales.js": ("guided-locales.js", "text/javascript; charset=utf-8"),
            "/guided.css": ("guided.css", "text/css; charset=utf-8"),
        }
        route = urlsplit(self.path)
        if self.path in assets:
            name, mime = assets[self.path]
            self.respond(200, (ROOT / "bootstrap" / name).read_bytes(), mime)
        elif route.path == "/api/profiles" and self._paired():
            query = parse_qs(route.query, keep_blank_values=True)
            values = query.get("locale", ["en"])
            if set(query) - {"locale"} or len(values) != 1 or values[0] not in LOCALES:
                self.respond(422, {"error": "INVALID_LOCALE"})
                return
            try:
                catalog = localized_catalog(self.server.catalog_file, values[0])
            except (ValueError, OSError):
                self.respond(503, {"error": "CATALOG_UNAVAILABLE"})
            else:
                self.respond(200, catalog)
        elif route.path == "/api/module-plan" and self._paired():
            values = parse_qs(route.query, keep_blank_values=True)
            targets, profiles = values.get("target", []), values.get("profile", [])
            if (set(values) != {"target", "profile"} or len(targets) != 1 or len(profiles) != 1
                    or targets[0] not in {"local", "remote"}
                    or (profiles[0] != "default" and
                        (len(profiles[0]) > 244 or not DOMAIN.fullmatch(profiles[0])))):
                return self.respond(422, {"error": "INVALID_MODULE_PLAN_SCOPE"})
            return self.respond(200, self._module_plan(targets[0], profiles[0]))
        elif route.path == "/api/institution-preflight" and self._paired():
            values = parse_qs(route.query, keep_blank_values=True)
            profiles = values.get("profile", [])
            if set(values) != {"profile"} or len(profiles) != 1 or not DOMAIN.fullmatch(profiles[0]):
                return self.respond(422, {"error": "INVALID_PROFILE"})
            source = getattr(self.server, "harran_source", None)
            if isinstance(source, LazyHarranSource) and profiles[0] == HARRAN and not source.available():
                return self.respond(200, {"readiness": "NEXTCONFIG_UNAVAILABLE", "canStart": False})
            if source is not None and profiles[0] == HARRAN:
                self.respond(200, {"readiness": "LOCAL_SOURCE_PREVIEW", "canStart": True,
                                   "harranSourceState": source.snapshot(),
                                   "harranProgress": source.progress_stage() if isinstance(source, HarranSource) else None})
            else:
                self.respond(200, {"readiness": self.server.institution_preflight(profiles[0]), "canStart": False})
        elif self.path in {"/api/status", "/api/report"} and self._paired():
            if self.path == "/api/status":
                state = self.server.gate.state()
                source = getattr(self.server, "harran_source", None)
                self.respond(200, {"state": state, "progress": self.server.progress.snapshot(state),
                                   "harranSourceState": source.snapshot() if source is not None else None,
                                   "harranProgress": source.progress_stage() if isinstance(source, HarranSource) else None,
                                   "review": self.server.review, "canOpenPilot": self.server.can_open_pilot,
                                   "pilotHost": self.server.pilot_host() if state == "core_verified" else None})
            elif self.server.report.is_file():
                self.respond(200, self.server.report.read_bytes())
            else:
                self.respond(404, {})
        else:
            self.respond(404, {})

    def do_POST(self):
        origin = f"http://127.0.0.1:{self.server.server_port}"
        if not self._host() or self.headers.get("Origin") != origin or not self._paired():
            self.respond(403, {})
            return
        if self.path == "/api/start-harran-source":
            source = getattr(self.server, "harran_source", None)
            if source is None:
                return self.respond(404, {})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2048 or self.headers.get_content_type() != "application/json":
                    raise ValueError
                approved = json.loads(self.rfile.read(length))
                if (not isinstance(approved, dict) or set(approved) != {"profile", "approved", "username", "password", "modulePlan"}
                        or approved["profile"] != HARRAN or approved["approved"] is not True):
                    raise ValueError
                modules = approve_module_plan(approved["modulePlan"], self._module_plan("local", HARRAN))
                if frozenset(modules) != HARRAN_STARTABLE:
                    raise ValueError("Unsupported Harran selection")
                username, credential = read_operator(io.StringIO(json.dumps({"username": approved["username"], "password": approved["password"]})))
                credentials = {"username": username, "credential": credential}
            except (ValueError, UnicodeError):
                return self.respond(422, {})
            if self.server.gate.state() != "waiting" or not source.start(credentials):
                return self.respond(409, {})
            return self.respond(202, {"harranSourceState": "running"})
        if self.path in {"/api/open-pilot", "/api/confirm-browser-check"}:
            if (self.headers.get("Content-Length") != "2" or self.rfile.read(2) != b"{}"):
                self.respond(422, {})
                return
            if self.server.gate.state() != "core_verified":
                self.respond(409, {})
                return
            if self.path == "/api/open-pilot":
                try:
                    self.server.open_pilot()
                except Exception:
                    self.respond(503, {"error": "LOCAL_CHROME_UNAVAILABLE"})
                    return
                if self.server.review != "confirmed":
                    self.server.review = "browser_opened"
            elif self.server.review != "browser_opened":
                self.respond(409, {})
                return
            else:
                self.server.review = "confirmed"
            self.respond(200, {"review": self.server.review})
            return
        if self.path not in {"/api/start", "/api/confirm"}:
            self.respond(404, {})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 2048 or self.headers.get_content_type() != "application/json":
                raise ValueError
            raw = self.rfile.read(length).decode("utf-8")
            if self.path == "/api/start":
                source = getattr(self.server, "harran_source", None)
                if self.server.gate.state() != "waiting" or (source is not None and source.snapshot() != "waiting"):
                    self.respond(409, {})
                    return
                data = json.loads(raw)
                if not isinstance(data, dict) or set(data) != {"domain", "username", "password", "modulePlan"}:
                    raise ValueError
                modules = approve_module_plan(data.pop("modulePlan"), self._module_plan("local", "default"))
                domain = data.pop("domain")
                if not isinstance(domain, str):
                    raise ValueError
                domain = domain.strip().lower() or DEFAULT_DOMAIN
                if not DOMAIN.fullmatch(domain) or len(domain) > 244:
                    raise ValueError
                status = self.server.gate.start((domain, read_operator(io.StringIO(json.dumps(data))), modules))
            else:
                data = json.loads(raw)
                if not isinstance(data, dict) or set(data) != {"opened"}:
                    raise ValueError
                status = self.server.gate.confirm(data["opened"])
        except (ValueError, UnicodeError):
            self.respond(422, {})
            return
        self.respond(status, {"state": self.server.gate.state()})


def choose_pilot_network(subnets):
    used = [ipaddress.ip_network(value, strict=False) for value in subnets if value]
    for suffix in range(244, 256):
        candidate = private_network(f"10.203.{suffix}.0/24")
        if not any(candidate.overlaps(other) for other in used if other.version == 4):
            return candidate
    raise RuntimeError("No unused network remains in the local pilot address range.")

def available_pilot_network(env):
    ids = command(["docker", "network", "ls", "--quiet"], env, timeout=10,
                  capture_output=True, text=True).stdout.split()
    used = []
    if ids:
        raw = command(["docker", "network", "inspect", *ids], env, timeout=20,
                      capture_output=True, text=True).stdout
        used = [config.get("Subnet") for network in json.loads(raw)
                for config in network.get("IPAM", {}).get("Config") or []]
    return choose_pilot_network(used)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-catalog", type=Path, help="Private catalog fixture for an isolated local test")
    parser.add_argument("--harran-local-config", type=Path, help="Opt-in: clean, reviewed private NextConfig checkout")
    parser.add_argument("--harran-local-design", type=Path, help="Opt-in: clean NextDesign source checkout")
    parser.add_argument("--harran-local-tls", type=Path, help="Optional existing owner-only trusted local TLS directory")
    args = parser.parse_args()
    if bool(args.harran_local_config) != bool(args.harran_local_design):
        parser.error("Harran development preview requires both reviewed source checkouts")
    if args.harran_local_tls and not args.harran_local_config:
        parser.error("Local TLS reuse requires Harran development mode")
    env = environment()
    require_local_docker(env)
    os.umask(0o077)
    directory = Path(tempfile.mkdtemp(prefix="nextsetup-guided-"))
    project = "test-nextlife-session-" + secrets.token_hex(6)
    cert, key, state = (directory / name for name in ("cert.pem", "key.pem", "state"))
    def landing(prepared):
        domain, _, modules = prepared
        if frozenset(modules) != STARTABLE:
            raise ValueError("Unsupported Default selection")
        with (directory / "landing.log").open("w") as log:
            command(["bash", "bootstrap/check-public-landing.sh", domain], env,
                    stdout=log, stderr=log, timeout=180)
    pilot_domain = None
    def core(prepared):
        nonlocal pilot_domain
        domain, operator, modules = prepared
        if frozenset(modules) != STARTABLE:
            raise ValueError("Unsupported Default selection")
        portal_host, identity_host = f"nextlife.{domain}", f"nextid.{domain}"
        with (directory / "core.log").open("w") as log:
            command(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                     "-keyout", str(key), "-out", str(cert), "-subj", "/CN=NextLife local setup",
                     "-addext", f"subjectAltName=DNS:{portal_host},DNS:{identity_host}"],
                    env, stdout=log, stderr=log, timeout=20)
            prepare(state, domain, cert, key, ipaddress.IPv4Address("127.0.0.1"),
                    available_pilot_network(env), project, True, operator, guided_local=True)
            command(["bash", "examples/default/domain/install.sh", str(state), "--ca-file", str(cert)],
                    {**env, "COMPOSE_PROGRESS":"plain", "NEXTSETUP_PROGRESS":"1",
                     "NEXTSETUP_GUIDED_LOCAL":"1", "NEXTLIFE_SETUP_PROJECT":project},
                    stdout=log, stderr=log, timeout=600)
            pilot_domain = domain
    with HTTPServer(("127.0.0.1", 0), GuidedHandler) as server:
        if args.harran_local_config:
            try:
                server.harran_source = HarranSource(args.harran_local_config, args.harran_local_design, directory / "harran-source", tls=args.harran_local_tls)
            except (OSError, ValueError, subprocess.SubprocessError):
                parser.error("Harran development preview requires a fresh, reviewed source checkout")
        elif sys.platform == "darwin":
            configured_tls = os.environ.get("HARRAN_TRUSTED_TLS_DIR")
            server.harran_source = LazyHarranSource(ROOT, directory, Path(configured_tls) if configured_tls else None)
        server.gate = StageGate(landing, core, directory)
        server.institution_preflight = lambda profile: institution_preflight(profile, env, resolve_institution)
        server.progress = InstallProgress(directory / "core.log", project)
        server.can_open_pilot = browser_available()
        server.review = "pending"
        server.open_pilot = lambda: open_pilot(cert, directory, command, env, pilot_domain)
        server.pilot_host = lambda: f"nextlife.{pilot_domain}"
        server.catalog_file = args.test_catalog or public_catalog_snapshot(
            directory / "catalog.json", ROOT / "bootstrap" / "catalog.json"
        )
        server.report = directory / "error-report.json"
        server.secret = secrets.token_urlsafe(32)
        print(f"Private local wizard: http://127.0.0.1:{server.server_port}/#{server.secret}", flush=True)
        server.serve_forever()

if __name__ == "__main__":
    main()
