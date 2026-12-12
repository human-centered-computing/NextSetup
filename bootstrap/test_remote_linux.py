import http.client
from http.server import HTTPServer
import shutil
import subprocess
import threading
import unittest

from guided import GuidedHandler

class RemoteLinuxPanelTest(unittest.TestCase):
    def test_remote_panel_serves_offline_command_builder(self):
        server = HTTPServer(("127.0.0.1", 0), GuidedHandler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
        try:
            connection.request("GET", "/")
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            html = response.read().decode()
            self.assertIn('id="remote-setup" hidden', html)
            self.assertIn('src="/remote-linux.js"', html)
            self.assertIn('id="remote-linux-copy" disabled', html)
            connection.request("GET", "/remote-linux.js")
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            self.assertIn("text/javascript", response.headers["Content-Type"])
            javascript = response.read().decode()
            self.assertNotIn("fetch(", javascript)
        finally:
            connection.close()
            server.shutdown()
            server.server_close()
            worker.join()

        if shutil.which("node"):
            subprocess.run(["node", "-"], input=javascript + r"""
const assert = require('node:assert/strict');
const commands = module.exports;
const computed = commands(' Example.ORG ', '10.0.0.4');
assert.match(computed, /^python3 scripts\/setup-remote-linux\.py .+ --check/);
assert.match(computed, /\n\n# python3 .+ --apply$/);
const institution = commands('ignored-domain.org', '10.0.0.4', 'harran.edu.tr');
assert.match(institution, /--profile 'harran.edu.tr'/);
assert.match(institution, /--release-sha256 '<APPROVED_RELEASE_SHA256>'/);
assert(!institution.includes('--domain'));
assert.equal(commands("ignored-domain.org", "10.0.0.4", ""), "");
assert.equal(commands("ignored-domain.org", "10.0.0.4", "tenant.org'; echo invalid"), "");
for (const [domain, ip] of [['example.test','10.0.0.4'], ["example.org'; whoami",'10.0.0.4'],
  ['example.org','127.0.0.1'], ['example.org','10.0.0.999']]) {
  assert.equal(commands(domain, ip), '');
}
""", text=True, check=True)
