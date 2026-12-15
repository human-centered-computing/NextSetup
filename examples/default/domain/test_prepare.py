import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("prepare.py")


class BundleTests(unittest.TestCase):
    def test_installer_uses_pulls_and_runs_https_probe_with_test_doubles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            state, bins = root / "state", root / "bin"
            state.mkdir()
            bins.mkdir()
            (state / "compose.env").write_text(
                "NEXTLIFE_DOMAIN=example.test\nNEXTLIFE_LISTEN_IP=127.0.0.1\n"
                "NEXTLIFE_STATE_ID=" + "a" * 32 + "\n",
            )
            log = root / "docker.log"
            docker = bins / "docker"
            docker.write_text(
                '#!/bin/sh\nprintf "%s\\n" "$*" >> "$DOCKER_TEST_LOG"\n'
                'case "$1:$2" in\n'
                'version:*) echo linux/amd64;;\n'
                'volume:ls) [ -z "$DOCKER_RECOVERY" ] || echo hc-nextlife-domain_identity_data;;\n'
                'volume:inspect) echo aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa;;\n'
                'network:ls) [ -z "$DOCKER_EXISTING_NETWORK" ] || echo hc-nextlife-domain_edge;;\n'
                'esac\n',
            )
            curl = bins / "curl"
            curl.write_text(
                '#!/bin/sh\ncase "$*" in\n'
                '*nextlife.example.test:443:127.0.0.1*/health) echo ok;;\n'
                '*nextid.example.test:443:127.0.0.1*/.well-known/openid-configuration)'
                ' echo \'{"issuer":"https://nextid.example.test/realms/nextlife-local"}\';;\n'
                '*nextlife.example.test:443:127.0.0.1*/api/nextlife/config)'
                ' echo \'{"service":"nextlife","domain":"nextlife.example.test","scope":"bootstrap"}\';;\n'
                '*) exit 2;;\nesac\n',
            )
            for stub in (docker, curl):
                stub.chmod(0o700)
            out = subprocess.run(
                ["bash", str(SCRIPT.with_name("install.sh")), str(state)],
                env={**os.environ, "PATH": f"{bins}:" + os.environ["PATH"],
                     "DOCKER_TEST_LOG": str(log)},
                check=False, capture_output=True, text=True,
            )
            self.assertEqual(out.returncode, 0, out.stderr + out.stdout)
            self.assertIn("HTTPS portal and NextID issuer verified locally", out.stdout)
            ca_path = root / "synthetic cert.pem"
            ca_path.touch()
            trusted = subprocess.run(
                ["bash", str(SCRIPT.with_name("install.sh")), str(state),
                 "--ca-file", str(ca_path)],
                env={**os.environ, "PATH": f"{bins}:" + os.environ["PATH"],
                     "DOCKER_TEST_LOG": str(log)},
                check=False, capture_output=True, text=True,
            )
            self.assertEqual(trusted.returncode, 0, trusted.stderr + trusted.stdout)
            self.assertIn("HTTPS portal and NextID issuer verified locally", trusted.stdout)
            commands = log.read_text()
            self.assertIn("compose -p hc-nextlife-domain", commands)
            self.assertRegex(commands, r"compose .* pull")
            self.assertIn("up -d --no-build --pull never", commands)
            self.assertNotIn(" down ", commands)
            recovery_args = ["bash", str(SCRIPT.with_name("install.sh")), str(state),
                             "--network-cidr", "10.247.246.0/24"]
            recovery_env = {**os.environ, "PATH": f"{bins}:" + os.environ["PATH"],
                            "DOCKER_TEST_LOG": str(log), "DOCKER_RECOVERY": "1"}
            blocked = subprocess.run(recovery_args, env={**recovery_env, "DOCKER_EXISTING_NETWORK": "1"},
                                     capture_output=True, text=True)
            self.assertNotEqual(blocked.returncode, 0)
            self.assertIn("no project containers or networks", blocked.stderr)
            self.assertFalse((state / "network.override.yaml").exists())
            original = (state / "compose.env").read_bytes()
            recovered = subprocess.run(recovery_args, env=recovery_env, capture_output=True, text=True)
            self.assertEqual(recovered.returncode, 0, recovered.stdout + recovered.stderr)
            self.assertEqual(original, (state / "compose.env").read_bytes())
            self.assertIn("network.override.yaml", log.read_text())
            override = (state / "network.override.yaml").read_text()
            self.assertIn("subnet: 10.247.246.0/26", override)
            self.assertIn("subnet: 10.247.246.64/26", override)
            self.assertIn("subnet: 10.247.246.128/26", override)
            changed = subprocess.run(recovery_args[:-1]+["10.247.245.0/24"],
                                     env=recovery_env, capture_output=True, text=True)
            self.assertNotEqual(changed.returncode, 0)
            self.assertIn("It was not changed", changed.stderr)
            log.write_text("")
            (state / "test-nextlife.bundle").touch()
            qa = subprocess.run(["bash", str(SCRIPT.with_name("install.sh")), str(state)],
                                env={**os.environ, "PATH": f"{bins}:" + os.environ["PATH"],
                                     "DOCKER_TEST_LOG": str(log),
                                     "NEXTLIFE_SETUP_PROJECT": "test-nextlife-setup"},
                                capture_output=True, text=True)
            self.assertEqual(qa.returncode, 0, qa.stderr)
            qa_commands = log.read_text()
            self.assertIn("compose -p test-nextlife-setup", qa_commands)
            self.assertIn("name=test-nextlife-setup_identity_data", qa_commands)
            self.assertNotIn("hc-nextlife-domain", qa_commands)
            self.assertNotIn(" down ", qa_commands)

            (state / "core-only.bundle").touch()
            (state / "compose.stage1.yaml").touch()
            core = subprocess.run(["bash", str(SCRIPT.with_name("install.sh")), str(state)],
                                  env={**os.environ, "PATH": f"{bins}:" + os.environ["PATH"],
                                       "DOCKER_TEST_LOG": str(log),
                                       "NEXTLIFE_SETUP_PROJECT": "test-nextlife-session-0123456789ab"},
                                  capture_output=True, text=True)
            self.assertEqual(core.returncode, 0, core.stderr)
            self.assertIn("Java bootstrap configuration verified", core.stdout)

    def test_core_only_render_contains_five_products_and_no_admin_promotion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cert, key, state = [root / name for name in ("cert.pem", "key.pem", "state")]
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                            "-keyout", str(key), "-out", str(cert), "-subj", "/CN=nextlife.example.test",
                            "-addext", "subjectAltName=DNS:nextlife.example.test,DNS:nextid.example.test"],
                           capture_output=True, check=True)
            cmd = [sys.executable, str(SCRIPT), "--core-only", "--operator-stdin", "--state", str(state),
                   "--cert", str(cert), "--key", str(key), "--domain", "example.test",
                   "--project", "test-nextlife-session-0123456789ab", "--network-cidr", "10.246.250.0/24"]
            fixture = json.dumps({"username":"fixture-user","password":"Fixture-long-pass!89"})
            result = subprocess.run(cmd, input=fixture, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((state / "core-only.bundle").exists())
            self.assertTrue((state / "compose.stage1.yaml").exists())
            compose = (state / "compose.yaml").read_text()
            self.assertIn("nextlife-java@sha256:", compose)
            self.assertEqual(compose.count("    image: "), 4) # Three products plus identity storage.
            self.assertEqual(compose.count("    ports:"), 1)
            self.assertNotIn("nextlog", compose) # The product belongs to the audited overlay.
            overlay = (state / "compose.stage1.yaml").read_text()
            self.assertEqual(overlay.count("    image: "), 3) # Two products and separate audit storage.
            self.assertIn("nextrole@sha256:", overlay)
            self.assertIn("nextlog@sha256:", overlay)
            routes = (state / "gateway.conf").read_text()
            self.assertIn("location = /api/nextlife/health", routes)
            self.assertIn("location = /api/nextlife/config", routes)
            self.assertNotIn("location /api/nextlife/", routes)
            raw = (state / "realm.json").read_text()
            self.assertNotIn("Fixture-long-pass!89", raw)
            realm = json.loads(raw)
            self.assertEqual(realm["users"][-1]["realmRoles"], ["nextid.view", "nextrole.view", "nextlog.audit.view"])
            self.assertEqual(len(realm["clients"]), 2)
            self.assertFalse(realm["clients"][0]["directAccessGrantsEnabled"])

    def test_stage_one_is_private_and_keeps_audit_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cert, key = root / "cert.pem", root / "key.pem"
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                            "-days", "1", "-keyout", str(key), "-out", str(cert),
                            "-subj", "/CN=nextlife.example.test", "-addext",
                            "subjectAltName=DNS:nextlife.example.test,DNS:nextid.example.test"],
                           check=True, capture_output=True)
            state = root / "state"
            common = [sys.executable, str(SCRIPT), "--stage1", "--domain", "example.test",
                      "--state", str(state), "--cert", str(cert), "--key", str(key),
                      "--network-cidr", "10.204.240.0/24"]
            self.assertNotEqual(subprocess.run(common, capture_output=True).returncode, 0)
            self.assertFalse(state.exists())
            cmd = common + ["--project", "test-nextlife-session-abcdeffedcba"]
            subprocess.run(cmd, check=True, capture_output=True)
            env = (state / "compose.env").read_text()
            self.assertRegex(env, r"NEXTLIFE_ROLE_SERVICE_SECRET=[0-9a-f]{48}")
            self.assertIn("nextlog.audit.view", json.loads((state / "realm.json").read_text())["users"][0]["realmRoles"])
            overlay = (state / "compose.stage1.yaml").read_text()
            self.assertNotIn("ports:", overlay)
            self.assertIn("internal: true", overlay)
            self.assertIn("10.204.240.192/26", (state / "network.override.yaml").read_text())
            self.assertEqual(stat.S_IMODE((state / "compose.env").stat().st_mode), 0o600)

    def test_https_bundle_uses_one_domain_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cert, key = root / "cert.pem", root / "key.pem"
            subprocess.run([
                "openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                "-keyout", str(key), "-out", str(cert), "-subj", "/CN=nextlife.example.test",
                "-addext", "subjectAltName=DNS:nextlife.example.test,DNS:nextid.example.test",
            ], check=True, capture_output=True)
            state = root / "state"
            command = [sys.executable, str(SCRIPT), "--domain", "example.test", "--state",
                       str(state), "--cert", str(cert), "--key", str(key),
                       "--network-cidr", "10.247.246.0/24"]
            result = subprocess.run(command, check=True, capture_output=True, text=True)
            self.assertIn("no services started", result.stdout)
            compose = (state / "compose.yaml").read_text()
            image_lines = [line.strip().removeprefix("image: ")
                           for line in compose.splitlines() if line.strip().startswith("image: ")]
            self.assertEqual(len(image_lines), 3)
            self.assertIn("ghcr.io/human-centered-computing/nextdesign-frontend@sha256:df9c942bcee02a24c314f589da0413d03958449a6263bc8a819e7691fd1e8cc4", image_lines)
            self.assertNotIn("__PORTAL_IMAGE__", compose)
            for image in image_lines:
                self.assertRegex(image, r"^[a-z0-9./_-]+@sha256:[a-f0-9]{64}$")
            env = (state / "compose.env").read_text()
            self.assertRegex(env, r"NEXTLIFE_VIEWER_PASSWORD=[0-9a-f]{48}")
            self.assertNotIn("PASSWORD", result.stdout)
            self.assertEqual(stat.S_IMODE((state / "compose.env").stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE((state / "privkey.pem").stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(state.stat().st_mode), 0o700)
            runtime = json.loads((state / "runtime-config.json").read_text())
            self.assertEqual(runtime["portalHomeUrl"], "https://nextlife.example.test")
            self.assertEqual(runtime["auth"]["url"], "https://nextid.example.test")
            client = json.loads((state / "realm.json").read_text())["clients"][0]
            self.assertEqual(client["redirectUris"], ["https://nextlife.example.test/auth/callback"])
            self.assertNotIn("harran", (state / "gateway.conf").read_text())
            bad = [str(root / "wrong") if x == str(state) else
                   "different.test" if x == "example.test" else x for x in command]
            self.assertNotEqual(subprocess.run(bad, capture_output=True).returncode, 0)
            self.assertFalse((root / "wrong").exists())
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(env, (state / "compose.env").read_text())
            test_state = root / "synthetic state"
            test_args = [str(test_state) if x == str(state) else x for x in command]
            create_test = subprocess.run(test_args + ["--project", "test-nextlife-setup"],
                                         capture_output=True, text=True)
            self.assertEqual(create_test.returncode, 0, create_test.stderr)
            self.assertTrue((test_state / "test-nextlife.bundle").is_file())
            rejected_bind = subprocess.run(
                test_args + ["--project", "test-nextlife-setup", "--listen-ip", "0.0.0.0"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(rejected_bind.returncode, 0)
            self.assertIn("Test mode requires 127.0.0.1", rejected_bind.stderr)
            source = (test_state / "compose.yaml").read_text()
            self.assertNotIn("container_name:", source)
            self.assertNotIn("external: true", source)
            for bad in ("fc00::/24", "8.8.8.0/24", "10.1.0.0/25", "10.1.0.1/24"):
                rejected = subprocess.run(command[:-1] + [bad], capture_output=True, text=True)
                self.assertEqual(rejected.returncode, 2)
                self.assertIn("private IPv4", rejected.stderr)


if __name__ == "__main__":
    unittest.main()
