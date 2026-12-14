"""Opt-in, pinned Harran development installation. Not an image release."""
import os
import json
from pathlib import Path
import subprocess
import sys
import threading

PROFILE = "harran.edu.tr"
APPROVED_CONFIG = "a915cf619395da7a28efeacfdedd9b7ce17b63e7"
APPROVED_ORIGINS = {
    "https://github.com/human-centered-computing/nextconfig.git",
    "git@github.com:human-centered-computing/nextconfig.git",
}

# Allowlist the known source-run stages; these are not the full NextSetup catalog.
# NextNotify may bootstrap before the portal with reviewed NextConfig revisions.
MODULES = ("NextLog", "NextRole", "NextID", "NextNotify", "NextLife")
STAGES = {"LOCAL_HOST_AND_PORTS_READY": "configure", "RENDER_ISOLATED_COMPOSE": "configure",
          **{f"BUILD_{name}": f"build_{name}" for name in MODULES},
          **{f"START_{name}": f"start_{name}" for name in MODULES},
          "CHECK_IDENTITY_BOOTSTRAP": "verify", "WAIT_IDENTITY_BOOTSTRAP": "verify",
          "CORE_HEALTHY_BROWSER_ACCEPTANCE_PENDING": "verify"}

def log_tail(path):
    try:
        with path.open("rb") as handle:
            end = handle.seek(0, os.SEEK_END)
            handle.seek(max(0, end - 256_000))
            return handle.read().decode(errors="replace").splitlines()
    except OSError:
        return []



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

    def start(self, credentials=None):
        with self.lock:
            if self.state != "waiting":
                return False
            self.credentials = credentials
            self.state = "running"
            threading.Thread(target=self._run, daemon=True).start()
            return True

    def snapshot(self):
        with self.lock:
            return self.state

    def progress_stage(self):
        # Return an allowlisted phase, never Git output, Docker logs or credentials.
        run = self.evidence.parent / "harran-source.log"
        stage = "configure" if run.exists() else "config_source"
        if not run.exists() and any(line.startswith("Fetching the reviewed NextDesign")
                                    for line in log_tail(run.with_name("harran-source-preparation.log"))):
            stage = "design_source"
        for line in reversed(log_tail(run)):
            if line in STAGES:
                stage = STAGES[line]
                break
        order = ["config_source", "design_source", "configure",
                 *(f"{verb}_{name}" for name in MODULES for verb in ("build", "start")), "verify"]
        with self.lock:
            previous = getattr(self, "latest_stage", "config_source")
            self.latest_stage = max(previous, stage, key=order.index)
            return self.latest_stage

    def _run(self):
        outcome = "failed"
        try:
            self._verify()
            with self.evidence.parent.joinpath("harran-source.log").open("wb") as log:
                os.chmod(log.name, 0o600)
                credentials = self.credentials
                self.credentials = None
                done = subprocess.run(
                    [sys.executable, "-I", str(self.config / "scripts/apply-harran-source.py"),
                     "--apply", "--nextdesign", str(self.design), "--output", str(self.evidence),
                     *(["--reuse-local-tls", str(self.tls)] if self.tls else []),
                     *(["--operator-stdin"] if credentials else [])],
                    cwd=self.config, stdout=log, stderr=log, timeout=7200,
                    **({"input": json.dumps(credentials).encode()} if credentials else {"stdin": subprocess.DEVNULL}),
                    env=getattr(self, "source_environment", None),
                )
            markers = log_tail(self.evidence.parent / "harran-source.log")
            if done.returncode == 0 and "CORE_HEALTHY_BROWSER_ACCEPTANCE_PENDING" in markers:
                outcome = "browser_review_pending"
            elif done.returncode != 0 and markers and markers[-1] == "LOCAL_DOCKER_NETWORK_POOL_EXHAUSTED":
                outcome = "docker_network_capacity"
            elif any(line.startswith("LOCAL_PORT_OCCUPIED:") for line in markers):
                outcome = "port_occupied"
            elif any(line.startswith("LOCAL_HOST_MAPPING_REQUIRED:") for line in markers):
                outcome = "local_hosts_required"
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        finally:
            with self.lock:
                self.state = outcome



class LazyHarranSource(HarranSource):
    """The normal Mac wizard prepares private sources only after Harran approval."""

    def __init__(self, installer_root, state_dir, tls=None):
        self.root = installer_root
        self.workspace = state_dir / "harran-reviewed-sources"
        self.config = self.workspace / "config"
        self.design = self.workspace / "design"
        self.evidence = state_dir / "harran-source"
        self.tls = tls
        self.lock = threading.Lock()
        self.state = "waiting"
        self.access_granted = False

    def available(self):
        if self.access_granted:
            return True
        try:
            probe = subprocess.run(
                ["gh", "api", "--hostname", "github.com", "/repos/human-centered-computing/nextconfig",
                 "--jq", ".full_name"],
                text=True, capture_output=True, timeout=6, stdin=subprocess.DEVNULL,
            )
            self.access_granted = (probe.returncode == 0 and
                                   probe.stdout.strip().lower() == "human-centered-computing/nextconfig")
        except (OSError, subprocess.SubprocessError):
            return False
        return self.access_granted

    def start(self, credentials=None):
        return self.available() and super().start(credentials)

    def _run(self):
        try:
            with (self.evidence.parent / "harran-source-preparation.log").open("wb") as log:
                os.chmod(log.name, 0o600)
                result = subprocess.run(
                    ["bash", str(self.root / "scripts/start-harran-mac.sh"), "--prepare-only", str(self.workspace)],
                    cwd=self.root, stdin=subprocess.DEVNULL, stdout=log, stderr=log, timeout=1800,
                )
            if result.returncode:
                raise ValueError("Source preparation did not complete")
        except (OSError, ValueError, subprocess.SubprocessError):
            with self.lock:
                self.credentials = None
                self.state = "failed"
            return
        # The shell helper's Git settings apply only to its subprocess. The approved
        # project source may use SSH URLs, so use the user's GitHub CLI HTTPS helper
        # for the subsequent pinned source fetch too, without editing their Git config.
        self.source_environment = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_COUNT": "4",
            "GIT_CONFIG_KEY_0": "credential.helper", "GIT_CONFIG_VALUE_0": "",
            "GIT_CONFIG_KEY_1": "credential.https://github.com.helper", "GIT_CONFIG_VALUE_1": "!gh auth git-credential",
            "GIT_CONFIG_KEY_2": "url.https://github.com/.insteadOf", "GIT_CONFIG_VALUE_2": "git@github.com:",
            "GIT_CONFIG_KEY_3": "protocol.file.allow", "GIT_CONFIG_VALUE_3": "never"}
        super()._run()
