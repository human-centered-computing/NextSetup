import ipaddress
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from guided import prepare, private_network
from pilot_browser import chrome_arguments

class GuidedDomainTest(unittest.TestCase):
    def test_selected_domain_is_used_for_gateway_oidc_and_chrome_without_public_dns(self):
        domain, project = "muratdelen.com", "test-nextlife-session-aabbccddeeff"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cert, key, state = root / "cert.pem", root / "key.pem", root / "state"
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                            "-subj", "/CN=NextLife local setup", "-out", str(cert), "-keyout", str(key),
                            "-addext", f"subjectAltName=DNS:nextlife.{domain},DNS:nextid.{domain}"],
                           capture_output=True, check=True)
            loopback = ipaddress.IPv4Address("127.0.0.1")
            subnet = private_network("10.203.246.0/24")
            with self.assertRaisesRegex(ValueError, "reserved .test"):
                prepare(state, domain, cert, key, loopback, subnet, project, True)
            with self.assertRaisesRegex(ValueError, "loopback"):
                prepare(state, domain, cert, key, ipaddress.IPv4Address("192.0.2.1"), subnet, project, True, guided_local=True)
            prepare(state, domain, cert, key, loopback, subnet, project, True, guided_local=True)
            runtime = json.loads((state / "runtime-config.json").read_text())
            self.assertNotIn("deploymentMode", runtime)
            self.assertEqual(runtime["auth"]["url"], f"https://nextid.{domain}")
            self.assertFalse(runtime["features"]["localUser"])
            realm = json.loads((state / "realm.json").read_text())
            self.assertIn(f"https://nextlife.{domain}/auth/callback", realm["clients"][0]["redirectUris"])
            self.assertIn(f"nextid.{domain}", (state / "gateway.conf").read_text())
            self.assertIn("NEXTLIFE_LISTEN_IP=127.0.0.1", (state / "compose.env").read_text())
            self.assertEqual((state / "guided-local-domain").read_text().strip(), domain)
            def command(args, env, **kwargs):
                return subprocess.run(args, env=env, check=True, **kwargs)
            args = chrome_arguments(cert, root, command, None, domain)
            self.assertEqual(args[-1], f"https://nextlife.{domain}/")
            self.assertIn(f"--host-resolver-rules=MAP nextlife.{domain} 127.0.0.1, MAP nextid.{domain} 127.0.0.1, MAP * ~NOTFOUND", args)
            self.assertNotIn("--ignore-certificate-errors", args)
            with self.assertRaisesRegex(ValueError, "Invalid local"):
                chrome_arguments(cert, root, command, None, "foo.com, MAP * 127.0.0.1")
