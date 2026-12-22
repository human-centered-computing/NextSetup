import http.client
import json
from http.server import ThreadingHTTPServer
import subprocess
import threading
import unittest
from unittest.mock import Mock

from service_control import ServiceHandler, ServiceOperations
from service_inventory import INSPECT, PS, inventory


PROJECT = "nextlife-0123456789abcdef"
API = "a" * 64
DATABASE = "b" * 64


def member(container, state):
    return {"id": container, "state": state}


class ModuleOperationsTest(unittest.TestCase):
    def setUp(self):
        self.run = Mock(return_value="running\thealthy\n")
        self.control = ServiceOperations(self.run, PROJECT)

    def test_start_only_verified_existing_members_and_wait_in_order(self):
        self.control.groups = Mock(side_effect=[
            {"nextlife-core": [], "nextvoice": [member(DATABASE, "exited"), member(API, "exited")]},
            {"nextlife-core": [], "nextvoice": [member(DATABASE, "running"), member(API, "running")]},
        ])
        result, sent = self.control.change({"id": "nextvoice", "action": "start", "confirm": True})
        self.assertEqual((result, sent["service"]["state"]), (200, "running"))
        commands = [call.args[0][:2] + call.args[0][-1:] for call in self.run.call_args_list]
        self.assertEqual(commands, [["docker", "start", DATABASE], ["docker", "inspect", DATABASE],
                                    ["docker", "start", API], ["docker", "inspect", API]])

    def test_stop_only_leaf_api_and_leave_its_dependencies(self):
        self.control.groups = Mock(side_effect=[
            {"nextlife-core": [], "nextsupport": [member(DATABASE, "running"), member(API, "running")]},
            {"nextlife-core": [], "nextsupport": [member(DATABASE, "running"), member(API, "exited")]},
        ])
        code, body = self.control.change({"id": "nextsupport", "action": "stop", "confirm": True})
        self.assertEqual((code, body["service"]["state"]), (200, "stopped"))
        self.run.assert_called_once_with(["docker", "stop", API], timeout=40)

    def test_missing_core_and_malformed_input_fail_closed(self):
        self.control.groups = Mock(return_value={"nextsupport": [member(API, "running")]})
        for value in (
            {"id": "nextsupport", "action": "stop", "confirm": False},
            {"id": "nextlife-core", "action": "stop", "confirm": True},
            {"id": "nextunknown", "action": "start", "confirm": True},
            {"id": {}, "action": [], "confirm": True},
            {"id": "nextsupport", "action": "stop", "confirm": True, "command": "any"},
        ):
            self.assertEqual(self.control.change(value)[0], 422)
        self.assertEqual(self.control.change({"id": "nextorg", "action": "stop", "confirm": True}),
                         (409, {"error": "STOP_PROTECTED"}))
        self.assertEqual(self.control.change({"id": "nextsupport", "action": "stop", "confirm": True})[0], 409)
        self.run.assert_not_called()

    def test_docker_failure_does_not_expose_output_or_report_success(self):
        self.control.groups = Mock(return_value={"nextlife-core": [], "nextsupport": [member(API, "running")]})
        self.run.side_effect = subprocess.CalledProcessError(1, "docker", stderr="secret raw stderr")
        self.assertEqual(self.control.change({"id": "nextsupport", "action": "stop", "confirm": True}),
                         (503, {"error": "OPERATION_NOT_VERIFIED"}))


class ServiceInventoryTest(unittest.TestCase):
    def test_injected_docker_runner_checks_compose_label_before_accepting(self):
        project = "nextlife-local-nextsupport"
        lines = f"{API}\t{project}\tapi\n"
        labels = {"com.docker.compose.project": project, "com.docker.compose.service": "api"}
        reply = "\t".join(map(json.dumps, [labels, "running", {"edge": {}}, {}]))
        run = Mock(side_effect=[lines, reply])
        rows = inventory(PROJECT, run)
        self.assertEqual(rows[0]["id"], API)
        self.assertEqual(run.call_args_list[0].args[0], ["docker", "ps", "-a", "--no-trunc", "--format", PS])
        self.assertEqual(run.call_args_list[1].args[0], ["docker", "inspect", "--format", INSPECT, API])
        labels["com.docker.compose.project"] = "unexpected-project"
        run = Mock(side_effect=[lines, "\t".join(map(json.dumps, [labels, "running", {}, {}]))])
        with self.assertRaises(RuntimeError):
            inventory(PROJECT, run)


class PairedModuleHttpTest(unittest.TestCase):
    def test_exact_host_origin_and_pair_are_required(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), ServiceHandler) as server:
            server.secret = "a" * 43
            server.operations = Mock()
            server.operations.services.return_value = []
            server.operations.change.return_value = (200, {"changed": False})
            task = threading.Thread(target=server.serve_forever, daemon=True)
            task.start()
            origin = f"http://127.0.0.1:{server.server_port}"
            headers = {"Content-Type": "application/json", "Origin": origin,
                       "Authorization": "Bearer " + server.secret}
            body = json.dumps({"id": "nextsupport", "action": "stop", "confirm": True})
            conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            try:
                for extra in ({"Origin": "http://nextlife.localhost"}, {"Host": "wrong"}, {"Authorization": "Bearer wrong"}):
                    conn.request("POST", "/api/services/operation", body, {**headers, **extra})
                    res = conn.getresponse()
                    self.assertEqual(res.status, 403)
                    self.assertIsNone(res.getheader("Access-Control-Allow-Origin"))
                    res.read()
                server.operations.change.assert_not_called()
                conn.request("GET", "/api/services")
                res = conn.getresponse()
                self.assertEqual(res.status, 403)
                res.read()
                conn.request("GET", "/api/services", headers=headers)
                self.assertEqual(json.loads(conn.getresponse().read()), {"services": []})
                conn.request("POST", "/api/services/operation", body, headers)
                res = conn.getresponse()
                self.assertEqual(res.status, 200)
                self.assertEqual(json.loads(res.read()), {"changed": False})
                server.operations.change.assert_called_once_with(json.loads(body))
            finally:
                conn.close()
                server.shutdown()
                task.join()


if __name__ == "__main__":
    unittest.main()
