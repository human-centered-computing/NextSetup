import tempfile
import unittest
from pathlib import Path
from harran_source import LazyHarranSource

class HarranProgressTest(unittest.TestCase):
    def test_progress_uses_only_markers_and_never_regresses(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=LazyHarranSource(root,root)
            prep=root/"harran-source-preparation.log"
            run=root/"harran-source.log"
            self.assertEqual(source.progress_stage(),"config_source")
            prep.write_text("Fetching the reviewed NextDesign source from GitHub…\n")
            self.assertEqual(source.progress_stage(),"design_source")
            run.write_text("BUILD_NextLog\nnot a public log line\nSTART_NextLog\nBUILD_NextRole\n")
            self.assertEqual(source.progress_stage(),"build_NextRole")
            run.write_text("x"*260000)
            self.assertEqual(source.progress_stage(),"build_NextRole")
            run.write_text("CORE_HEALTHY_BROWSER_ACCEPTANCE_PENDING\n")
            self.assertEqual(source.progress_stage(),"verify")

    def test_optional_notify_build_and_start_precede_portal_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = LazyHarranSource(root, root)
            run = root / "harran-source.log"
            run.write_text("START_NextID\nBUILD_NextNotify\nBUILD_NotAnApprovedModule\n")
            self.assertEqual(source.progress_stage(), "build_NextNotify")
            run.write_text("START_NextNotify\n")
            self.assertEqual(source.progress_stage(), "start_NextNotify")
            run.write_text("BUILD_NextLife\n")
            self.assertEqual(source.progress_stage(), "build_NextLife")
            run.write_text("WAIT_IDENTITY_BOOTSTRAP\n")
            self.assertEqual(source.progress_stage(), "verify")
