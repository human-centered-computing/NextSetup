import http.client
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
