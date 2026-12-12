"""Host dispatch tests, never calling the real Docker daemon."""
import errno
import os
from pathlib import Path
import pty
import select
import shutil
import socket
import subprocess
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parent
CMD = ["bash", "bootstrap/nextdocker.sh", "default-core-test"]

class Dispatch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="nextdocker-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for d in ("bootstrap", "scripts", "bin"):
            (self.root/d).mkdir()
        shutil.copyfile(HERE/"nextdocker.sh", self.root/"bootstrap/nextdocker.sh")
        self.log = self.root/"actions"
        self.env = dict(os.environ, PATH=f"{self.root}/bin:"+os.environ["PATH"],
                        FAKE_LOG=str(self.log), TEST_ENDPOINT=f"unix://{self.root}/docker.sock",
                        TMPDIR=str(self.root), DOCKER_HOST="ssh://ambient.example.test",
                        NEXTLIFE_PROFILE="harran", NEXTLIFE_LISTEN_IP="0.0.0.0",
                        COMPOSE_FILE="unreviewed.yaml")
        self.local = socket.socket(socket.AF_UNIX)
        self.addCleanup(self.local.close)
        self.local.bind(str(self.root/"docker.sock"))
        self.fake("bin/docker", """
printf '%s\\n' "docker $*" >> "$FAKE_LOG"
case "$1" in
context) [[ "$2" == show ]] && { echo local-test; exit 0; }; echo "$TEST_ENDPOINT";;
*) exit 98;;
esac
""")
        self.fake("bin/openssl", """printf '%s\\n' "openssl $*" >> "$FAKE_LOG" """)
        self.fake("scripts/setup.sh", """
printf '%s\\n' "installer $*" >> "$FAKE_LOG"
printf '%s\\n' "env:${NEXTLIFE_PROFILE-unset}:${COMPOSE_FILE-unset}:${DOCKER_HOST-unset}:${DOCKER_CONTEXT-unset}" >> "$FAKE_LOG"
""")

    def fake(self, path, body):
        executable = self.root/path
        executable.write_text("#!/bin/bash\n"+body)
        executable.chmod(0o700)

    def terminal(self, phrase, args=CMD):
        master, slave = pty.openpty()
        proc = subprocess.Popen(args, cwd=self.root, env=self.env, stdin=slave, stdout=slave, stderr=slave)
        os.close(slave)
        data = bytearray()
        sent = False
        try:
            deadline = time.monotonic() + 6
            while time.monotonic() < deadline:
                if not select.select([master], [], [], .1)[0]:
                    if proc.poll() is not None:
                        break
                    continue
                try:
                    extra = os.read(master, 8192)
                except OSError as exc:
                    if exc.errno != errno.EIO:
                        raise
                    break
                data.extend(extra)
                if not sent and b"to approve" in data:
                    os.write(master, (phrase+"\n").encode())
                    sent = True
            return proc.wait(timeout=2), data.decode(errors="replace")
        finally:
            os.close(master)
            if proc.poll() is None:
                proc.kill()
                proc.wait()

    def test_wrong_or_missing_consent_has_no_side_effect(self):
        self.assertEqual(self.terminal("yes")[0], 0)
        self.assertFalse(self.log.exists())

    def test_institution_with_extra_args_refused(self):
        code,_ = self.terminal("START DEFAULT CORE", CMD[:2]+["harran"])
        self.assertEqual(code, 2)
        self.assertFalse(self.log.exists())

    def test_pipe_cannot_approve(self):
        p = subprocess.run(CMD, cwd=self.root, env=self.env, input="START DEFAULT CORE\n", capture_output=True, text=True)
        self.assertEqual(p.returncode, 2)
        self.assertFalse(self.log.exists())

    def test_remote_context_never_dispatches(self):
        self.env["TEST_ENDPOINT"] = "ssh://another-machine"
        self.assertEqual(self.terminal("START DEFAULT CORE")[0], 1)
        self.assertNotIn("installer", self.log.read_text())
        self.assertNotIn("openssl", self.log.read_text())

    def test_only_exact_local_profile_dispatches(self):
        self.assertEqual(self.terminal("START DEFAULT CORE")[0], 0)
        log = self.log.read_text()
        self.assertIn("installer --profile default --non-interactive --domain example.test --test --listen-ip 127.0.0.1 --state ", log)
        self.assertIn("env:unset:unset:unset:local-test", log)
        self.assertIn("subjectAltName=DNS:nextlife.example.test,DNS:nextid.example.test", log)
        self.assertEqual(log.count("installer "), 1)
        path = next(self.root.glob("nextsetup-dispatch.*"))
        self.assertEqual(path.stat().st_mode & 0o777, 0o700)

if __name__ == "__main__":
    unittest.main()
