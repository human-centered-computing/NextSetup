import tempfile
import unittest
from pathlib import Path
from install_progress import InstallProgress

class ProgressTest(unittest.TestCase):
    def test_real_checkpoints_advance_without_exposing_log(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "private.log"
            project = "test-nextlife-session-aabbccddeeff"
            progress = InstallProgress(path, project)
            self.assertEqual(progress.snapshot("starting_core")["services"]["nextid"], "waiting")
            with path.open("w") as w:
                w.write("secret-value-should-not-leak\nNEXTSETUP_PROGRESS pull\n")
                w.write(" Image ghcr.io/human-centered-computing/nextid@sha256:"+"1"*64+" Pulling\n")
            snap = progress.snapshot("starting_core")
            self.assertEqual(snap["services"]["nextid"], "downloading")
            self.assertNotIn("secret-value", str(snap))
            with path.open("a") as w:
                w.write(" Image ghcr.io/human-centered-computing/nextid@sha256:"+"1"*64+" Pulled\n")
            self.assertEqual(progress.snapshot("starting_core")["services"]["nextid"], "downloaded")
            with path.open("a") as w:
                w.write("NEXTSETUP_PROGRESS start\n")
                w.write(f" Container {project}-nextid-1 Starting\n")
                w.write(" Container test-nextlife-session-ffeeddccbbaa-nextrole-1 Healthy\n")
            snap = progress.snapshot("starting_core")
            self.assertEqual(snap["services"]["nextid"], "starting")
            self.assertEqual(snap["services"]["nextrole"], "downloaded")
            with path.open("a") as w:
                w.write("NEXTSETUP_PROGRESS verify\nNEXTSETUP_PROGRESS https passed\n")
            snap = progress.snapshot("starting_core")
            self.assertTrue(all(value == "ready" for value in snap["services"].values()))
            self.assertEqual(snap["checks"], {"https": "passed", "identity": "checking"})
            with path.open("a") as w:
                w.write("NEXTSETUP_PROGRESS identity passed\n")
            self.assertEqual(progress.snapshot("core_verified")["checks"]["identity"], "passed")

    def test_failure_does_not_claim_untested_checks_passed(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "private.log"
            path.write_text("NEXTSETUP_PROGRESS start\n")
            snap = InstallProgress(path, "test-nextlife-session-aabbccddeeff").snapshot("failed")
            self.assertTrue(snap["interrupted"])
            self.assertEqual(snap["checks"]["identity"], "waiting")
