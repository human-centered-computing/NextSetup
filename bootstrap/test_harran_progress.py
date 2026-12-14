import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from harran_source import HarranSource, LazyHarranSource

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

    def test_network_capacity_uses_exact_terminal_failure_marker_only(self):
        marker = b"LOCAL_DOCKER_NETWORK_POOL_EXHAUSTED"
        cases = ((1, marker + b"\n", "docker_network_capacity"),
                 (0, marker + b"\n", "failed"),
                 (1, marker + b" extra\n", "failed"),
                 (1, marker + b"\nother failure\n", "failed"))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for status, output, expected in cases:
                with self.subTest(status=status, output=output):
                    source = LazyHarranSource(root, root)
                    source.credentials = None
                    def run(command, **kwargs):
                        kwargs["stdout"].write(output)
                        return subprocess.CompletedProcess(command, status)
                    with patch.object(source, "_verify"), patch("harran_source.subprocess.run", side_effect=run):
                        HarranSource._run(source)
                    self.assertEqual(source.snapshot(), expected)
