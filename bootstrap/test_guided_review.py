import http.client
import json
from http.server import HTTPServer
from types import SimpleNamespace
import threading
import unittest

from guided import GuidedHandler

class ReviewGateTest(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), GuidedHandler)
        self.server.secret = "synthetic-pairing"
        self.server.gate = SimpleNamespace(state=lambda: self.state)
        self.server.review = "pending"
        self.opened = 0
        self.server.open_pilot = self.record_open
        self.state = "starting_core"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def record_open(self):
        self.opened += 1

    def post(self, action, *, paired=True, body="{}"):
        port = self.server.server_port
        headers = {"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json"}
        if paired:
            headers["Authorization"] = "Bearer synthetic-pairing"
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            connection.request("POST", "/api/"+action, body, headers)
            response = connection.getresponse()
            response.read()
            return response.status
        finally:
            connection.close()

    def test_cannot_launch_or_confirm_early_or_without_pairing(self):
        self.assertEqual(self.post("open-pilot"), 409)
        self.state = "core_verified"
        self.assertEqual(self.post("open-pilot", paired=False), 403)
        self.assertEqual(self.post("open-pilot", body='{"url":"https://example.com"}'), 422)
        self.assertEqual(self.post("confirm-browser-check"), 409)
        self.assertEqual(self.opened, 0)
        self.assertEqual(self.post("open-pilot"), 200)
        self.assertEqual(self.server.review, "browser_opened")
        self.assertEqual(self.post("confirm-browser-check"), 200)
        self.assertEqual(self.server.review, "confirmed")

    def test_legacy_start_rejected_before_credentials_or_runtime(self):
        self.state = "waiting"
        def no_start(*args):
            self.fail("Legacy runtime must not start")
        self.server.gate.start = no_start
        self.server.harran_source = SimpleNamespace(start=no_start, snapshot=lambda: "waiting")
        for route in ("start", "start-harran-source"):
            self.assertEqual(self.post(route, paired=False), 403)
            self.assertEqual(self.post(route), 409)

    def test_optional_modules_are_opt_in_and_review_never_starts(self):
        def request(method, body=None):
            conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=2)
            try:
                headers = {"Authorization": "Bearer synthetic-pairing", "Content-Type": "application/json",
                           "Origin": f"http://127.0.0.1:{self.server.server_port}"}
                conn.request(method, "/api/module-selection", body, headers)
                response = conn.getresponse()
                return response.status, json.loads(response.read())
            finally:
                conn.close()
        status, policy = request("GET")
        self.assertEqual(status, 200)
        self.assertEqual(policy["required"], ["NextLife", "NextDesign", "NextID", "NextRole", "NextLog"])
        self.assertEqual(policy["requested"], [])
        self.assertEqual(policy["optional"], [])
        self.assertEqual(len(set(policy["recommended"])), 14)
        self.assertNotIn("NextLog", policy["recommended"])
        self.assertFalse(policy["canStart"])
        for selection in (["NextRole"], ["NextAI","NextAI"], ["external"], [{}]):
            self.assertEqual(request("POST", json.dumps({"requested":selection}))[0], 422)
        status, review = request("POST", '{"requested":["NextAI","NextShield"]}')
        self.assertEqual(status, 200)
        self.assertEqual(review["requested"], ["NextAI", "NextShield"])
        self.assertFalse(review["canStart"])
        self.assertEqual(review["readiness"], "SELECTED_RUNTIME_NOT_VERIFIED")
        self.assertEqual(self.post("module-selection", paired=False), 403)
