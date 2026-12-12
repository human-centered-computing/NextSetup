import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).with_name("render.py")


def invoke(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, check=False,
    )


class HostPlanTests(unittest.TestCase):
    def check_aligned(self, plan, domain):
        portal = f"https://nextlife.{domain}"
        identity = f"https://nextid.{domain}"
        issuer = f"{identity}/realms/nextlife-local"
        self.assertEqual(plan["baseDomain"], domain)
        self.assertEqual(plan["portal"]["portalHomeUrl"], portal)
        self.assertEqual(plan["portal"]["auth"]["url"], identity)
        self.assertEqual(plan["identity"]["environment"]["KC_HOSTNAME"], identity)
        self.assertEqual(plan["identity"]["issuer"], issuer)
        self.assertEqual(plan["identity"]["discoveryUrl"], issuer + "/.well-known/openid-configuration")
        self.assertEqual(plan["proxy"]["portalCspConnectAndFrameOrigin"], identity)
        self.assertEqual(plan["proxy"]["tlsHostnames"], [f"nextlife.{domain}", f"nextid.{domain}"])
        realm = plan["identity"]["realmPatch"]
        self.assertEqual(realm["sslRequired"], "all")
        client = realm["client"]
        self.assertEqual(client["clientId"], plan["portal"]["auth"]["clientId"])
        self.assertEqual(client["redirectUris"], [portal + "/auth/callback"])
        self.assertEqual(client["webOrigins"], [portal])
        self.assertEqual(client["attributes"]["post.logout.redirect.uris"], portal + "/")
        self.assertEqual(client["attributes"]["pkce.code.challenge.method"], "S256")

    def test_default(self):
        result = invoke()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.check_aligned(json.loads(result.stdout), "muratdelen.com")

    def test_alternate_domain_updates_every_service(self):
        result = invoke("--domain", "Department.Example.TEST")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.check_aligned(json.loads(result.stdout), "department.example.test")
        self.assertNotIn("muratdelen.com", result.stdout)
        self.assertNotIn("harran", result.stdout)

    def test_malformed_domain_rejected_before_output(self):
        for value in ("https://example.org", "example.org/path", "example.org:443",
                      "*.example.org", "a..example.org", "a-.org", "local", "127.0.0.1",
                      "a.org\nInjected", "-a.org", "a.org.", "örnek.org", "K.org",
                      "a" * 64 + ".org", "a.org "):
            with self.subTest(value=value):
                result = invoke("--domain", value)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
