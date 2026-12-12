import http.client
import json
from http.server import HTTPServer
from types import SimpleNamespace
import threading
import unittest
from unittest.mock import patch

from guided import GuidedHandler

class ReviewGateTest(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), GuidedHandler)
        self.server.secret = "synthetic-pairing"
        self.server.gate = SimpleNamespace(state=lambda: self.state)
        self.server.review = "pending"
        self.opened = 0
        self.approved = []
        self.server.gate.start = lambda prepared: (self.approved.append(prepared[2]), 202)[1]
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

    def get_plan(self, target="local", profile="default", paired=True):
        h = {"Authorization": "Bearer synthetic-pairing"} if paired else {}
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=2)
        try:
            c.request("GET", f"/api/module-plan?target={target}&profile={profile}", headers=h)
            status = c.getresponse()
            return status.status, json.loads(status.read())
        finally:
            c.close()

    @staticmethod
    def approval(plan):
        return {"revision": plan["revision"], "selected": [x["id"] for x in plan["modules"] if x["defaultOn"]],
                "acceptLimitedPreview": True}

    def test_default_preview_rejects_stale_unknown_and_missing_module_choices(self):
        self.state = "waiting"
        self.assertEqual(self.get_plan(paired=False)[0], 404)
        self.assertEqual(self.get_plan(target="bogus")[0], 422)
        status, plan = self.get_plan()
        self.assertEqual(status, 200)
        self.assertTrue(plan["previewOnly"])
        rows = {x["id"]: x for x in plan["modules"]}
        for name in ("NextLife", "NextID", "NextLog", "NextRole", "NextDesign"):
            self.assertTrue(rows[name]["defaultOn"])
            self.assertTrue(rows[name]["locked"])
        for name in ("NextDeveloper", "NextNotify", "NextVote", "NextLoader"):
            self.assertTrue(rows[name]["required"])
            self.assertFalse(rows[name]["available"])
        self.assertEqual(rows["NextStore"]["reason"], "UNMAPPED_NAME")
        self.assertNotEqual(rows["NextStorage"]["reason"], "UNMAPPED_NAME")
        self.assertFalse(rows["NextAI"]["defaultOn"])
        base = {"domain":"example.invalid","username":"local-operator","password":"Fixture-long-pass!89"}
        self.assertEqual(self.post("start", body=json.dumps(base)), 422)
        for mutate in (
            lambda v: {**v, "acceptLimitedPreview": False},
            lambda v: {**v, "selected": v["selected"] + ["NextAI"]},
            lambda v: {**v, "selected": v["selected"][1:]},
            lambda v: {**v, "selected": v["selected"] + [v["selected"][0]]},
            lambda v: self.approval(self.get_plan(target="remote")[1]),
        ):
            invalid = mutate(self.approval(plan))
            self.assertEqual(self.post("start", body=json.dumps({**base, "modulePlan":invalid})), 422)
        self.assertEqual(self.approved, [])
        self.assertEqual(self.post("start", body=json.dumps({**base, "modulePlan": self.approval(plan)})), 202)
        self.assertEqual(set(self.approved[0]), {"NextLife","NextDesign","NextID","NextRole","NextLog"})

    def test_supporting_catalog_entries_do_not_appear_as_modules(self):
        from module_plan import CATALOG
        with patch.dict(CATALOG, {"modules": CATALOG["modules"] + ["Docker", "PostgreSQL", "Caddy"]}):
            for target in ("local", "remote"):
                rows = self.get_plan(target=target)[1]["modules"]
                self.assertTrue(all(row["id"].startswith("Next") for row in rows))
                self.assertTrue(any(row["id"] == "NextSupport" for row in rows))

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

    def test_harran_stays_disabled_without_local_source_and_requires_explicit_approval(self):
        self.state = "waiting"
        base = {"profile":"harran.edu.tr","approved":True,"username":"local-operator","password":"Fixture-long-pass!89"}
        self.assertFalse(self.get_plan(profile="harran.edu.tr")[1]["canStart"])
        self.assertEqual(self.post("start-harran-source", body=json.dumps(base)), 404)
        fixture = SimpleNamespace(state="waiting")
        def start(credentials):
            self.assertEqual(credentials["username"], "local-operator")
            self.assertEqual(credentials["credential"]["type"], "password")
            self.assertNotIn("password", credentials)
            if fixture.state != "waiting":
                return False
            fixture.state = "running"
            return True
        fixture.start = start
        fixture.snapshot = lambda: fixture.state
        self.server.harran_source = fixture
        plan = self.get_plan(profile="harran.edu.tr")[1]
        self.assertEqual(plan["mode"], "harran_source_preview")
        notify = next(m for m in plan["modules"] if m["id"] == "NextNotify")
        self.assertTrue(all(notify[key] for key in ("available", "required", "defaultOn", "locked")))
        without_notify = self.approval(plan)
        without_notify["selected"].remove("NextNotify")
        self.assertEqual(self.post("start-harran-source", body=json.dumps({**base, "modulePlan": without_notify})), 422)
        body = json.dumps({**base, "modulePlan": self.approval(plan)})
        self.assertEqual(self.post("start-harran-source", body=body, paired=False), 403)
        self.assertEqual(self.post("start-harran-source", body='{"profile":"harran.edu.tr","approved":false}'), 422)
        self.assertEqual(self.post("start-harran-source", body='{"profile":"example.edu","approved":true}'), 422)
        self.assertEqual(self.post("start-harran-source", body=body), 202)
        self.assertEqual(self.post("start-harran-source", body=body), 409)
