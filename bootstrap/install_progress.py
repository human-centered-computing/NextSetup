"""Turn only known Compose events and installer checkpoints into public-safe statuses."""
import re

SERVICES = ("gateway", "nextid", "nextrole", "nextlog", "postgres", "audit-database")
CHECKS = ("https", "identity")
IMAGE_SERVICES = {
    "ghcr.io/human-centered-computing/nextdesign-frontend": ("gateway",),
    "ghcr.io/human-centered-computing/nextid": ("nextid",),
    "ghcr.io/human-centered-computing/nextrole": ("nextrole",),
    "ghcr.io/human-centered-computing/nextlog": ("nextlog",),
    "docker.io/library/postgres": ("postgres", "audit-database"),
}
ORDER = ("waiting", "downloading", "downloaded", "starting", "ready")
IMAGE = re.compile(r"Image ([a-z0-9./_-]+)@sha256:[a-f0-9]{64} (Pulling|Pulled)")
SERVICE = re.compile(r"Container (test-nextlife-session-[a-f0-9]{12})-([a-z-]+)-1 (Creating|Created|Starting|Started|Waiting|Healthy|Unhealthy)")
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")

class InstallProgress:
    def __init__(self, path, project):
        self.path, self.project, self.offset = path, project, 0
        self.phase = "preparing"
        self.services = dict.fromkeys(SERVICES, "waiting")
        self.checks = dict.fromkeys(CHECKS, "waiting")

    def update(self, service, status):
        old = self.services[service]
        if old != "failed" and (status == "failed" or ORDER.index(status) >= ORDER.index(old)):
            self.services[service] = status

    def consume(self, line):
        line = ANSI.sub("", line).strip()
        if line == "NEXTSETUP_PROGRESS pull":
            self.phase = "downloading"
        elif line == "NEXTSETUP_PROGRESS start":
            self.phase = "starting"
            for service in SERVICES:
                self.update(service, "downloaded")
        elif line == "NEXTSETUP_PROGRESS verify":
            self.phase = "verifying"
            for service in SERVICES:
                self.update(service, "ready")
            self.checks = dict.fromkeys(CHECKS, "checking")
        elif line in {f"NEXTSETUP_PROGRESS {key} passed" for key in CHECKS}:
            self.checks[line.split()[1]] = "passed"
        elif (image := IMAGE.fullmatch(line)):
            for service in IMAGE_SERVICES.get(image[1], ()):
                self.update(service, "downloading" if image[2] == "Pulling" else "downloaded")
        elif (container := SERVICE.fullmatch(line)) and container[1] == self.project and container[2] in self.services:
            self.update(container[2], {"Healthy": "ready", "Unhealthy": "failed"}.get(container[3], "starting"))

    def snapshot(self, state):
        try:
            with self.path.open("rb") as log:
                log.seek(self.offset)
                for _ in range(4096):
                    data = log.readline(8192)
                    if not data or (len(data) < 8192 and not data.endswith(b"\n")):
                        break
                    self.offset = log.tell()
                    if len(data) < 8192:
                        self.consume(data.decode("utf-8", "replace"))
        except OSError:
            pass
        return {"phase": self.phase, "services": self.services.copy(), "checks": self.checks.copy(),
                "interrupted": state in ("failed", "report_failed")}
