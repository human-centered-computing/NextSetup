"""Paired host-only control for existing, allowlisted local module containers."""
import argparse
import json
import re
import secrets
import subprocess
import threading
import webbrowser
from http.server import ThreadingHTTPServer
from time import monotonic, sleep

from session import ROOT, Handler, command, environment, require_local_docker
from service_inventory import MODULES as KNOWN_MODULES, find_project, inventory, plan

# Anything not explicitly recognized as a leaf is start-only. Private data
# containers can start when needed, but are never stopped by this interface.
STOPPABLE = frozenset({"nextcontribution", "nextdeveloper", "nextsupport"})
_PROJECT = re.compile(r"nextlife-[a-f0-9]{8,64}")
_CONTAINER = re.compile(r"[a-f0-9]{64}")
STATE = '{{.State.Status}}\t{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}'
MODULES = frozenset(KNOWN_MODULES)


class ServiceOperations:
    def __init__(self, run, project, *, verify_timeout=35):
        if not _PROJECT.fullmatch(project):
            raise RuntimeError("Unrecognized local project.")
        self.run, self.project = run, project
        self.verify_timeout = verify_timeout
        self.lock = threading.Lock()

    def groups(self):
        return plan(inventory(self.project, self.run), self.project)[0]

    @staticmethod
    def entry(module, groups):
        members = groups.get(module)
        if "nextlife-core" not in groups or not members:
            return {"id": module, "state": "unverified", "canStart": False, "canStop": False,
                    "reason": "UNVERIFIED"}
        api = members[-1]
        # The UI depicts the module API. The data dependency is never presented
        # as an independently manageable service.
        state = "running" if api["state"] == "running" else "stopped"
        result = {"id": module, "state": state, "canStart": state == "stopped",
                  "canStop": state == "running" and module in STOPPABLE}
        if module not in STOPPABLE:
            result["reason"] = "STOP_PROTECTED"
        return result

    def services(self):
        groups = self.groups()
        return [self.entry(module, groups) for module in sorted(MODULES)]

    def checked_id(self, row):
        identifier = row["id"]
        if not _CONTAINER.fullmatch(identifier):
            raise RuntimeError("Unverified container identifier.")
        return identifier

    def ready(self, identifier, deadline):
        while True:
            result = self.run(["docker", "inspect", "--format", STATE, identifier], timeout=8).strip().split("\t")
            if len(result) == 2 and result[0] == "running" and result[1] in ("healthy", "none"):
                return result[1]
            if len(result) != 2 or result[0] == "exited" or (len(result) == 2 and result[1] == "unhealthy"):
                raise RuntimeError("Container did not reach readiness.")
            if monotonic() >= deadline:
                raise TimeoutError("Container readiness not confirmed.")
            sleep(0.7)

    def change(self, body):
        if (not isinstance(body, dict) or set(body) != {"id", "action", "confirm"} or
                not isinstance(body["id"], str) or not isinstance(body["action"], str) or
                body["id"] not in MODULES or body["action"] not in {"start", "stop"} or body["confirm"] is not True):
            return 422, {"error": "INVALID_OPERATION"}
        module, action = body["id"], body["action"]
        if action == "stop" and module not in STOPPABLE:
            return 409, {"error": "STOP_PROTECTED"}
        if not self.lock.acquire(blocking=False):
            return 409, {"error": "OPERATION_IN_PROGRESS"}
        try:
            groups = self.groups()
            current = self.entry(module, groups)
            if current["state"] == "unverified":
                return 409, {"error": "UNVERIFIED", "service": current}
            if current["state"] == ("running" if action == "start" else "stopped"):
                return 200, {"service": current, "changed": False}
            if action == "stop":
                # Stop only the app, not its database, shared services, or data.
                self.run(["docker", "stop", self.checked_id(groups[module][-1])], timeout=40)
            else:
                deadline = monotonic() + self.verify_timeout
                for member in groups[module]:
                    identifier = self.checked_id(member)
                    if member["state"] != "running":
                        self.run(["docker", "start", identifier], timeout=20)
                    self.ready(identifier, deadline)
            verified = self.entry(module, self.groups())
            if verified["state"] != ("running" if action == "start" else "stopped"):
                return 503, {"error": "VERIFY_FAILED", "service": verified}
            return 200, {"service": verified, "changed": True}
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
            return 503, {"error": "OPERATION_NOT_VERIFIED"}
        finally:
            self.lock.release()


class ServiceHandler(Handler):
    def do_GET(self):
        if not self._host():
            return self.respond(403, {})
        assets = {"/": ("services.html", "text/html; charset=utf-8"),
                  "/services.js": ("services.js", "text/javascript; charset=utf-8"),
                  "/guided.css": ("guided.css", "text/css; charset=utf-8")}
        if self.path in assets:
            filename, mime = assets[self.path]
            return self.respond(200, (ROOT / "bootstrap" / filename).read_bytes(), mime)
        if self.path != "/api/services":
            return self.respond(404, {})
        if not self._paired():
            return self.respond(403, {})
        try:
            return self.respond(200, {"services": self.server.operations.services()})
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
            return self.respond(503, {"error": "DOCKER_UNAVAILABLE"})

    def do_POST(self):
        if (not self._host() or self.headers.get("Origin") != f"http://127.0.0.1:{self.server.server_port}"
                or not self._paired()):
            return self.respond(403, {})
        if self.path != "/api/services/operation":
            return self.respond(404, {})
        # No other input channel can provide executable options or arguments.
        try:
            count = int(self.headers.get("Content-Length", "0"))
            if not 0 < count <= 256 or self.headers.get_content_type() != "application/json":
                raise ValueError
            body = json.loads(self.rfile.read(count))
        except (ValueError, OSError):
            return self.respond(422, {"error": "INVALID_OPERATION"})
        status, result = self.server.operations.change(body)
        return self.respond(status, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", help="Known local installation project; defaults to the unique verified installation")
    parser.add_argument("--open-browser", action="store_true", help="Open the private dashboard locally")
    args = parser.parse_args()
    env = environment()
    require_local_docker(env)

    def run(argv, timeout=12):
        return command(argv, env, capture_output=True, text=True, timeout=timeout).stdout

    project = args.project or find_project(run)
    operations = ServiceOperations(run, project)
    if "nextlife-core" not in operations.groups():
        parser.error("Cannot verify the local NextLife Compose project.")
    with ThreadingHTTPServer(("127.0.0.1", 0), ServiceHandler) as server:
        server.secret = secrets.token_urlsafe(32)
        server.operations = operations
        expiry = threading.Timer(30 * 60, server.shutdown)
        expiry.daemon = True
        expiry.start()
        local_url = f"http://127.0.0.1:{server.server_port}/#{server.secret}"
        if args.open_browser and webbrowser.open(local_url, new=2):
            print("NextSetup yerel servis ekranı açıldı. Bu pencereyi kapatınca eşleştirme biter.", flush=True)
        else:
            print(f"Özel NextSetup adresi: {local_url}", flush=True)
        try:
            server.serve_forever()
        finally:
            expiry.cancel()


if __name__ == "__main__":
    main()
