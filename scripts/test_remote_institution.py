import importlib.util
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

file = Path(__file__).with_name("setup-remote-linux.py")
spec = importlib.util.spec_from_file_location("remote_cli_fixture", file)
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)
from remote_institution import COMPOSE, RELEASE, load_reviewed, project_for, release, validate_graph

class InstitutionRemoteTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.profile = "selected.example.org"
        self.folder = self.root / self.profile
        self.folder.mkdir()
        self.cert, self.key = self.root / "cert.pem", self.root / "key.pem"
        self.cert.touch()
        self.key.touch(mode=0o600)
        self.ip = "10.0.1.10"
        self.images = {name: f"ghcr.io/human-centered-computing/{name}@sha256:" + (str(i)*64)
                       for i, name in enumerate(("nextlife", "nextid", "gateway"), 1)}
        self.plan = {"schemaVersion": 1, "kind": "institution", "deploymentEnabled": True, "profileKey": self.profile,
                     "baseDomain": self.profile, "defaultLocale": "tr",
                     "origins":{"nextlife": f"https://portal.{self.profile}", "nextid": f"https://login.{self.profile}"},
                     "modules":[{"id": name, "image": image} for name, image in self.images.items()]}
        self.graph = {"services": {name: {"image": image, "platform": "linux/amd64"} for name, image in self.images.items()}}
        mounts = [{"type": "bind", "source": str(p.resolve()), "target": f"/tls/{p.name}", "read_only": True} for p in (self.cert, self.key)]
        self.graph["services"]["gateway"].update(volumes=mounts, ports=[{"host_ip": self.ip, "target":443,"published":"443"}])
        self.pin = self.write_package()

    def put(self, path, data):
        raw = json.dumps(data).encode()
        (self.folder / path).write_bytes(raw)
        return sha256(raw).hexdigest()

    def write_package(self):
        return self.put(RELEASE, {"schemaVersion": 1, "profileKey":self.profile, "target":"linux/amd64",
                                "linuxAcceptance": "approved", "composeSha256": self.put(COMPOSE, self.graph),
                                "profileSha256": self.put("install-profile.json", self.plan)})

    def test_gate_fails_wrong_pin_missing_package_or_changed_stack(self):
        for pin in ("", "1"*64):
            with self.assertRaises(ValueError):
                release(self.profile, self.root, pin)
        self.put(COMPOSE, {})
        with self.assertRaises(ValueError):
            release(self.profile, self.root, self.pin)
        self.pin = self.write_package()
        (self.folder / RELEASE).unlink()
        with self.assertRaises(ValueError):
            release(self.profile, self.root, self.pin)

    def test_release_requires_exact_selected_profile(self):
        with self.assertRaises(ValueError):
            release("different.example.org", self.root, self.pin)
        selected, _, graph = release(self.profile, self.root, self.pin)
        self.assertEqual(selected["profileKey"], self.profile)
        self.assertEqual(graph, self.graph)
        self.assertNotEqual(project_for(self.profile), project_for("different.example.org"))

    def test_rejects_docker_socket_extra_hosts_and_non_tls_ports(self):
        plan, _, graph = release(self.profile, self.root, self.pin)
        def validate():
            return validate_graph(graph, plan, self.ip, self.cert.resolve(), self.key.resolve(), project_for(self.profile))
        self.assertEqual(validate(), self.images)
        gateway = graph["services"]["gateway"]
        gateway["volumes"].append({"type":"bind","source":"/var/run/docker.sock","target":"/var/run/docker.sock","read_only":True})
        with self.assertRaises(ValueError):
            validate()
        gateway["volumes"].pop()
        gateway["extra_hosts"] = ["a:127.0.0.1"]
        with self.assertRaises(ValueError):
            validate()
        del gateway["extra_hosts"]
        gateway["ports"][0]["host_ip"] = "0.0.0.0"
        with self.assertRaises(ValueError):
            validate()

    def test_cli_applies_only_selected_graph_and_never_falls_back(self):
        args = SimpleNamespace(profile=self.profile, nextconfig=self.root, release_sha256=self.pin,
                               listen_ip=self.ip, env_file=None, cert=self.cert, key=self.key, apply=False)
        prefix = ["docker", "compose", "-p", project_for(self.profile)]
        with patch.object(cli, "check") as preflight, patch.object(cli, "compose_config", return_value=(prefix, self.graph)), patch.object(cli.subprocess, "run") as run:
            self.assertEqual(cli.deploy_institution(args), 0)
            run.assert_not_called()
            self.assertIn("portal." + self.profile, preflight.call_args.args[2])
            args.apply = True
            self.assertEqual(cli.deploy_institution(args), 0)
            self.assertEqual([x.args[0][len(prefix)] for x in run.call_args_list[:2]], ["pull", "up"])
            self.assertIn("--no-build", run.call_args_list[1].args[0])
            self.assertEqual(run.call_count, 4)
            run.reset_mock()
            args.release_sha256 = "4"*64
            self.assertEqual(cli.deploy_institution(args), 1)
            run.assert_not_called()
