"""Opt-in, pinned Harran development installation. Not an image release."""
import os
import subprocess
import sys
import threading

PROFILE = "harran.edu.tr"
APPROVED_CONFIG = "3ddea27c707bda4cba27c3a2a1f8071b99a6264d"
APPROVED_ORIGINS = {
    "https://github.com/human-centered-computing/nextconfig.git",
    "git@github.com:human-centered-computing/nextconfig.git",
}


class HarranSource:
    def __init__(self, config, design, evidence, tls=None):
        self.config = config.resolve(strict=True)
        self.design = design.resolve(strict=True)
        self.evidence = evidence
        self.tls = tls
        self.lock = threading.Lock()
        self.state = "waiting"
        self._verify()

    def _git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.config), *args],
                                       text=True, timeout=4, stderr=subprocess.DEVNULL).strip()

    def _verify(self):
        if (self._git("remote", "get-url", "origin") not in APPROVED_ORIGINS
                or self._git("rev-parse", "HEAD") != APPROVED_CONFIG
                or self._git("status", "--porcelain")
                or (self.config / "harran.edu.tr/.runtime").exists()
                or not self.design.is_dir()):
            raise ValueError("A fresh, reviewed Harran source checkout is required")

    def start(self):
        with self.lock:
            if self.state != "waiting":
                return False
            self.state = "running"
            threading.Thread(target=self._run, daemon=True).start()
            return True

    def snapshot(self):
        with self.lock:
            return self.state

    def _run(self):
        outcome = "failed"
        try:
            self._verify()
            with self.evidence.parent.joinpath("harran-source.log").open("wb") as log:
                os.chmod(log.name, 0o600)
                done = subprocess.run(
                    [sys.executable, "-I", str(self.config / "scripts/apply-harran-source.py"),
                     "--apply", "--nextdesign", str(self.design), "--output", str(self.evidence),
                     *(["--reuse-local-tls", str(self.tls)] if self.tls else [])],
                    cwd=self.config, stdin=subprocess.DEVNULL, stdout=log, stderr=log, timeout=7200,
                )
            with self.evidence.parent.joinpath("harran-source.log").open() as log:
                markers = log.read(200_000).splitlines()
            if done.returncode == 0 and "CORE_HEALTHY_BROWSER_ACCEPTANCE_PENDING" in markers:
                outcome = "browser_review_pending"
            elif any(line.startswith("LOCAL_PORT_OCCUPIED:") for line in markers):
                outcome = "port_occupied"
            elif any(line.startswith("LOCAL_HOST_MAPPING_REQUIRED:") for line in markers):
                outcome = "local_hosts_required"
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        finally:
            with self.lock:
                self.state = outcome
