import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

file = Path(__file__).with_name("setup-remote-linux.py")
spec = importlib.util.spec_from_file_location("setup_remote_linux", file)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)

class RemoteLinuxTests(unittest.TestCase):
    def run_main(self, mode, *, docker_endpoint="unix:///var/run/docker.sock", listeners="",
                 dns_addresses=None, resource=False, platform="Linux"):
        with TemporaryDirectory() as temp:
            state = Path(temp) / "state"
            cert, key = Path(temp) / "fullchain.pem", Path(temp) / "privkey.pem"
            cert.touch()
            key.touch()
            args = ["setup", mode, "--domain", "example.org", "--listen-ip", "10.0.0.4",
                    "--cert", str(cert), "--key", str(key), "--state", str(state)]
            def docker(*parts):
                if parts[0] == "context":
                    return docker_endpoint
                if parts[0] == "version":
                    return "linux/amd64"
                if parts[0] in {"container", "volume", "network"}:
                    return "existing" if resource else ""
                return "Docker Compose version v2"
            with patch.object(setup.sys, 'argv', args), patch.dict(setup.os.environ, {}, clear=True), \
                    patch.object(setup.platform, 'system', return_value=platform), \
                    patch.object(setup.platform, 'machine', return_value='x86_64'), \
                    patch.object(setup.shutil, 'which', return_value='/bin/tool'), \
                    patch.object(setup, 'docker', side_effect=docker), \
                    patch.object(setup, 'check_certificate') as check_cert, \
                    patch.object(setup.socket, 'gethostbyname_ex', return_value=('host', [], ['203.0.113.20'] if dns_addresses is None else dns_addresses)), \
                    patch.object(setup.subprocess, 'check_output', side_effect=['2: eth0 inet 10.0.0.4/24 scope global eth0', listeners]), \
                    patch.object(setup.subprocess, 'call', return_value=0) as deploy:
                rc = setup.main()
                self.assertFalse(state.exists())
                if deploy.called:
                    self.assertEqual(deploy.call_args.args[0][2:5], ['--profile', 'default', '--non-interactive'])
                    self.assertEqual(deploy.call_args.args[0][-2:], ['--state', str(state)])
                return rc, deploy.call_count, check_cert.call_count

    def test_check_never_calls_installer(self):
        self.assertEqual(self.run_main("--check"), (0, 0, 1))

    def test_apply_waits_for_preflight_then_runs_default(self):
        self.assertEqual(self.run_main("--apply"), (0, 1, 1))

    def test_preflight_stops_non_linux_remote_engine_or_existing_project(self):
        for kwargs in ({"platform":"Darwin"}, {"docker_endpoint":"ssh://other"}, {"resource":True}):
            self.assertEqual(self.run_main("--apply", **kwargs), (1, 0, 0))

    def test_preflight_stops_missing_dns_and_busy_https(self):
        for kwargs in ({"listeners":"LISTEN 443"}, {"dns_addresses":[]}):
            self.assertEqual(self.run_main("--apply", **kwargs), (1, 0, 1))
