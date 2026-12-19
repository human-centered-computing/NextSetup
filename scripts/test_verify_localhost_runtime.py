import contextlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest.mock import patch

M = runpy.run_path(str(Path(__file__).with_name("verify-localhost-runtime.py")))
CLASSIFY = M["classify"]
REQ = M["request"]
MAIN = M["main"]

class LocalRuntimeProbe(unittest.TestCase):
    def test_json_apis_reject_generic_spa_success(self):
        self.assertEqual(CLASSIFY(200,b"text/html",b"<html>","json"),"html-or-non-json-not-api")
        self.assertEqual(CLASSIFY(200,b"application/json",b"<html>","json"),"invalid-json")

    def test_authentication_does_not_count_as_health(self):
        for status in (401,403):
            self.assertEqual(CLASSIFY(status,b"application/json",b"{}","json"),"protected-without-session")

    def test_exact_issuer_required(self):
        self.assertEqual(CLASSIFY(200,b"application/json",b'{"issuer":"https://unexpected.example/id/realms/nextlife"}',"oidc"),"issuer-mismatch")
        self.assertEqual(CLASSIFY(200,b"application/json",json.dumps({"issuer":M["ISSUER"]}).encode(),"oidc"),"issuer-matches")

    def test_registry_decodes_only_supported_shapes(self):
        for body in (b"null",b'{"modules":false}'):
            self.assertEqual(CLASSIFY(200,b"application/json",body,"registry"),"invalid-registry-shape")
        self.assertEqual(CLASSIFY(200,b"application/json",b'{"modules":[]}',"registry"),"registry-json")

    def test_no_redirects_or_proxy_or_auth_are_used(self):
        with patch("subprocess.run",return_value=subprocess.CompletedProcess([],0,b"{}\n200\tapplication/json",b"")) as call:
            result,_=REQ("/api/nextlife/health","json")
        args=call.call_args[0][0]
        self.assertIn("nextlife.localhost:80:127.0.0.1",args)
        self.assertIn("--noproxy",args)
        self.assertNotIn("--location",args)
        self.assertNotIn("--header",args)
        self.assertEqual(result["status"],200)

    def test_home_fallback_detected_and_payload_omitted(self):
        def curl(args, **kwargs):
            route=args[-1].split("nextlife.localhost")[-1]
            if route in ("/home","/nextcode/"):
                return subprocess.CompletedProcess([],0,b"<html>SENSITIVE</html>\n200\ttext/html",b"")
            if route=="/api/modules":
                return subprocess.CompletedProcess([],0,b'{"modules":[{"id":"nextid","note":"SENSITIVE"},{"id":"nextid"},{"id":"not-a-module"}]}\n200\tapplication/json',b"")
            return subprocess.CompletedProcess([],0,b'{}\n200\tapplication/json',b"")
        buffer=io.StringIO()
        with patch("subprocess.run",side_effect=curl), contextlib.redirect_stdout(buffer):
            MAIN()
        self.assertNotIn("SENSITIVE",buffer.getvalue())
        d=json.loads(buffer.getvalue())
        self.assertTrue(d["nextcode"]["same_body_as_home"])
        self.assertEqual(d["registry"]["ids"],["nextid"])

if __name__ == "__main__":
    unittest.main()
