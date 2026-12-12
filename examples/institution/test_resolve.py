import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from resolve import InvalidProfile, resolve

PROFILE = "tenant.example"
SRC = Path(__file__).with_name("resolve.py")


def fixture():
    return {
        "schemaVersion": 1,
        "kind": "institution",
        "profileKey": PROFILE,
        "deploymentEnabled": True,
        "baseDomain": PROFILE,
        "defaultLocale": "tr",
        "origins": {
            "nextlife": "https://workspace.tenant.example",
            "nextid": "https://identity.tenant.example",
        },
        "modules": [
            {"id": "nextlife", "image": "ghcr.io/human-centered-computing/fake-ui@sha256:" + "a" * 64},
            {"id": "nextid", "image": "ghcr.io/human-centered-computing/fake-id@sha256:" + "b" * 64},
        ],
    }


class ResolveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.selected = self.root / PROFILE
        self.selected.mkdir()
        self.manifest = self.selected / "install-profile.json"

    def write(self, obj):
        self.manifest.write_text(json.dumps(obj), encoding="utf-8")

    def run_cli(self, profile=PROFILE, root=None):
        return subprocess.run(
            [sys.executable, str(SRC), "--nextconfig", str(root or self.root), "--profile", profile],
            capture_output=True, text=True, check=False,
        )

    def test_one_command_honors_exact_profile_origins_and_image_pins(self):
        obj = fixture()
        self.write(obj)
        before = self.manifest.read_bytes()
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = {key: value for key, value in obj.items() if key in
                    {"profileKey", "baseDomain", "defaultLocale", "origins", "modules"}}
        self.assertEqual(json.loads(result.stdout), expected)
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_disabled_fails_closed_before_resolving_fields(self):
        self.write({"deploymentEnabled": False, "confidential": "must-not-print"})
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("not enabled", result.stderr)
        self.assertNotIn("must-not-print", result.stderr)

    def test_missing_checkout_or_manifest_fails_without_fallback(self):
        self.write(fixture())
        self.assertEqual(self.run_cli(root=self.root / "missing").returncode, 2)
        self.assertEqual(self.run_cli(profile="another.example").returncode, 2)
        self.manifest.unlink()
        (self.selected / "profile.json").write_text(json.dumps(fixture()))
        self.assertEqual(self.run_cli().returncode, 2)

    def test_explicit_keyword_and_paths_fail_closed(self):
        self.write(fixture())
        for key in ["default", "../tenant.example", "tenant.example/../other", "https://tenant.example", "127.0.0.1"]:
            with self.subTest(key=key):
                self.assertEqual(self.run_cli(profile=key).returncode, 2)

    def test_folder_and_profile_and_domain_must_agree(self):
        for field in ["profileKey", "baseDomain"]:
            with self.subTest(field=field):
                obj = fixture()
                obj[field] = "another.example"
                self.write(obj)
                with self.assertRaisesRegex(InvalidProfile, "match selected institution"):
                    resolve(self.root, PROFILE)

    def test_malformed_changed_and_outside_origins_rejected(self):
        for origin in ["http://id.tenant.example", "https://attacker.example",
                       "https://id.tenant.example.evil.example", "https://id.tenant.example/path",
                       "https://another@id.tenant.example", "https://id.tenant.example:8443"]:
            with self.subTest(origin=origin):
                obj = fixture()
                obj["origins"]["nextid"] = origin
                self.write(obj)
                with self.assertRaises(InvalidProfile):
                    resolve(self.root, PROFILE)

    def test_unpinned_wrong_registry_missing_core_duplicate_or_no_modules(self):
        for kind in ["tag", "registry", "missing", "empty", "duplicate"]:
            with self.subTest(kind=kind):
                obj = fixture()
                if kind == "tag":
                    obj["modules"][0]["image"] = "ghcr.io/human-centered-computing/fake-ui:latest"
                elif kind == "registry":
                    obj["modules"][0]["image"] = obj["modules"][0]["image"].replace("ghcr.io", "attacker.example")
                elif kind == "missing":
                    obj["modules"].pop()
                elif kind == "empty":
                    obj["modules"].clear()
                else:
                    obj["modules"].append(obj["modules"][1])
                self.write(obj)
                with self.assertRaises(InvalidProfile):
                    resolve(self.root, PROFILE)

    def test_symlinked_institution_manifest_or_checkout_rejected(self):
        secret = self.root / "other-file"
        secret.write_text(json.dumps(fixture()))
        self.manifest.symlink_to(secret)
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.manifest.unlink()
        other = self.root / "actual-profile"
        self.selected.rename(other)
        self.selected.symlink_to(other, target_is_directory=True)
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.selected.unlink()
        other.rename(self.selected)
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        self.assertEqual(self.run_cli(root=alias).returncode, 2)

    def test_unexpected_sensitive_keys_and_duplicate_json_not_printed(self):
        obj = fixture()
        obj["password"] = "must-not-print"
        self.write(obj)
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("must-not-print", result.stderr)
        self.manifest.write_text('{"secret-value": 1, "secret-value": 2}')
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate", result.stderr)
        self.assertNotIn("secret-value", result.stderr)


if __name__ == "__main__":
    unittest.main()
