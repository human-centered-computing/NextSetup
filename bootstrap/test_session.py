import json
import secrets
import threading
import time
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import HTTPServer
from session import Handler, Installation, PLAN

class SessionTest(unittest.TestCase):
    def setUp(self):
        self.called = []
        self.release = threading.Event()
        def adapter():
            self.called.append("fixed pilot only")
            if not self.release.wait(4):
                raise RuntimeError("test wait")
        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.server.secret = secrets.token_urlsafe(32)
        self.server.installation = Installation(adapter)
        self.origin = f"http://127.0.0.1:{self.server.server_port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.release.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def http(self, path, body=None, token=True, origin=None):
        headers = {"Origin":origin or self.origin, "Content-Type":"application/json"}
        if token:
            headers["Authorization"] = "Bearer " + self.server.secret
        req = Request(self.origin + path, None if body is None else json.dumps(body).encode(), headers)
        try:
            with urlopen(req, timeout=2) as r:
                return r.status, json.load(r)
        except HTTPError as error:
            return error.code, json.load(error)

    def test_requires_pairing_confirmation_and_exact_profile(self):
        self.assertEqual(self.http("/api/start", PLAN, token=False)[0], 403)
        self.assertEqual(self.http("/api/start", PLAN, origin="https://example.invalid")[0], 403)
        self.assertEqual(self.http("/api/start", dict(PLAN,confirm=False))[0], 422)
        self.assertEqual(self.http("/api/start", dict(PLAN,confirm=1))[0], 422)
        self.assertEqual(self.http("/api/start", dict(PLAN,profile="harran"))[0], 422)
        self.assertEqual(self.http("/api/start", dict(PLAN,domain="customer.example"))[0], 422)
        self.assertEqual(self.http("/api/status", token=False)[0], 404)
        self.assertEqual(self.called, [])

    def test_approval_dispatches_once_and_reports_completion(self):
        self.assertEqual(self.http("/api/status")[1], {"state":"waiting"})
        self.assertEqual(self.http("/api/start", PLAN)[0], 202)
        self.assertEqual(self.http("/api/start", PLAN)[0], 409)
        self.assertEqual(self.http("/api/status")[1], {"state":"working"})
        self.release.set()
        until = time.monotonic() + 3
        while self.server.installation.state() == "working" and time.monotonic() < until:
            time.sleep(.01)
        self.assertEqual(self.http("/api/status")[1], {"state":"ready"})
        self.assertEqual(self.http("/api/start", PLAN)[0], 409)
        self.assertEqual(self.called, ["fixed pilot only"])

    def test_failed_adapter_cannot_report_ready(self):
        def unavailable():
            raise RuntimeError()
        self.server.installation = Installation(unavailable)
        self.assertEqual(self.http("/api/start", PLAN)[0], 202)
        until = time.monotonic() + 3
        while self.server.installation.state() == "working" and time.monotonic() < until:
            time.sleep(.01)
        self.assertEqual(self.http("/api/status")[1], {"state":"failed"})

if __name__ == "__main__":
    unittest.main()
