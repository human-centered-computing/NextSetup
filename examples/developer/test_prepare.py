import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("developer_prepare", Path(__file__).with_name("prepare.py"))
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class DeveloperBootstrapTest(unittest.TestCase):
    def test_private_unique_credentials_and_catalog_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            design, core, catalog = (root / name for name in ("design checkout", "core", "role"))
            for checkout in (design, core):
                checkout.mkdir()
                (checkout / "Dockerfile").touch()
            module = catalog / "Modules" / "NextExample"
            module.mkdir(parents=True)
            (module / "roles.json").write_text(json.dumps({
                "module": "nextexample", "roles": [
                    {"code": "nextexample.view", "enforcement": "IMPLEMENTED"},
                    {"code": "nextexample.future", "enforcement": "PLANNED"},
                ]
            }))
            first, second = root / "dev-one", root / "dev-two"
            self.assertEqual(prepare.provision(first, design, core, catalog, 18090),
                             "http://nextlife.localhost:18090")
            prepare.provision(second, design, core, catalog, 18091)
            self.assertNotEqual((first / "credentials.txt").read_text(), (second / "credentials.txt").read_text())
            for name in ("credentials.txt", "compose.env", "realm.json"):
                self.assertEqual((first / name).stat().st_mode & 0o777, 0o600)
            realm = json.loads((first / "realm.json").read_text())
            [user] = realm["users"]
            self.assertEqual(realm["realm"], "nextlife")
            self.assertEqual(user["username"], "superadmin")
            self.assertIn("nextexample.view", user["realmRoles"])
            self.assertNotIn("nextexample.future", user["realmRoles"])
            self.assertEqual(user["clientRoles"]["realm-management"], ["realm-admin"])
            self.assertNotIn("master", user["clientRoles"])
            self.assertNotIn((first / "credentials.txt").read_text().split("Password: ")[1].strip(),
                             (first / "realm.json").read_text())
            with self.assertRaises(ValueError):
                prepare.provision(first, design, core, catalog, 18090)
            (root / ".git").mkdir()
            with self.assertRaisesRegex(ValueError, "outside Git"):
                prepare.provision(root / "tracked-credentials", design, core, catalog, 18092)

    def test_gateway_keeps_identity_local(self):
        compose = (prepare.HERE / "compose.yaml").read_text()
        routes = (prepare.HERE / "routes.conf").read_text()
        self.assertIn("127.0.0.1:", compose)
        self.assertIn("server_name nextlife.localhost", routes)
        self.assertIn("location /id/ { return 404; }", routes)
        self.assertNotIn("realms/master", routes)


if __name__ == "__main__":
    unittest.main()
