import tempfile
import unittest
from pathlib import Path
from threading import Event
from stage_gate import StageGate

class ApprovalTests(unittest.TestCase):
    def test_no_confirmation_never_launches_core_and_saves_only_fixed_reason(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            called = []
            gate = StageGate(lambda _: None, called.append, folder)
            self.assertEqual(gate.confirm(True), 409)
            gate._step_landing("synthetic-private-input")
            self.assertEqual(gate.confirm(False), 202)
            report = (folder / "error-report.json").read_text()
            self.assertIn("LANDING_NOT_VISIBLE", report)
            self.assertNotIn("synthetic-private-input", report)
            self.assertEqual(called, [])
            self.assertEqual(gate.confirm(True), 409)

    def test_one_confirmation_starts_the_core_exactly_once(self):
        with tempfile.TemporaryDirectory() as folder:
            called, ready = [], Event()
            def start(operator):
                called.append(operator)
                ready.set()
            gate = StageGate(lambda _: None, start, Path(folder))
            gate._step_landing("synthetic-operator")
            self.assertEqual(gate.confirm("true"), 422)
            self.assertEqual(gate.confirm(True), 202)
            self.assertTrue(ready.wait(3))
            self.assertEqual(gate.confirm(True), 409)
            self.assertEqual(called, ["synthetic-operator"])
