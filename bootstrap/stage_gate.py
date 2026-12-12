"""Guided install state; only a verified landing can be accepted by the operator."""
from datetime import datetime, timezone
import json
import os
import secrets
import threading

class StageGate:
    def __init__(self, launch_landing, launch_core, directory):
        self._landing, self._core, self._directory = launch_landing, launch_core, directory
        self._lock, self._state = threading.Lock(), "waiting"
        self._prepared = None
        self._id = secrets.token_hex(12)

    def state(self):
        with self._lock:
            return self._state

    def start(self, prepared):
        with self._lock:
            if self._state != "waiting":
                return 409
            self._state = "starting_landing"
        threading.Thread(target=self._step_landing, args=(prepared,), daemon=True).start()
        return 202

    def _step_landing(self, prepared):
        try:
            self._landing(prepared)
        except Exception:
            self._fail("LANDING_START_FAILED", "public_landing")
            return
        with self._lock:
            self._prepared = prepared
            self._state = "awaiting_landing_confirmation"

    def confirm(self, opened):
        if type(opened) is not bool:
            return 422
        with self._lock:
            if self._state != "awaiting_landing_confirmation":
                return 409
            prepared, self._prepared = self._prepared, None
            self._state = "starting_core" if opened else "reporting"
        if not opened:
            self._fail("LANDING_NOT_VISIBLE", "public_landing")
        else:
            threading.Thread(target=self._step_core, args=(prepared,), daemon=True).start()
        return 202

    def _step_core(self, prepared):
        try:
            self._core(prepared)
        except Exception:
            self._fail("CORE_START_FAILED", "required_modules")
            return
        with self._lock:
            self._state = "core_verified"

    def _fail(self, code, stage):
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
        try:
            fd = os.open(self._directory / "error-report.json", flags, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as report:
                json.dump({"schemaVersion": 1, "installationId": self._id,
                           "timestamp": datetime.now(timezone.utc).isoformat(),
                           "stage": stage, "reason": code}, report)
                report.write("\n")
        except OSError:
            state = "report_failed"
        else:
            state = "failed"
        with self._lock:
            self._prepared = None
            self._state = state
