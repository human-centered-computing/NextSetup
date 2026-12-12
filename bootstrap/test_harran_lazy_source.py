import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from harran_source import LazyHarranSource


class LazyHarranSourceTest(TestCase):
    def test_normal_startup_does_not_touch_private_github_or_create_checkout(self):
        with TemporaryDirectory() as tmp, mock.patch("harran_source.subprocess.run") as run:
            state = Path(tmp)
            source = LazyHarranSource(state, state)
            self.assertEqual(source.snapshot(), "waiting")
            self.assertFalse(source.workspace.exists())
            run.assert_not_called()

    def test_harran_requires_the_exact_private_repository_before_start(self):
        with TemporaryDirectory() as tmp, mock.patch("harran_source.subprocess.run") as run:
            state = Path(tmp)
            source = LazyHarranSource(state, state)
            run.return_value = subprocess.CompletedProcess([], 0, "another-owner/nextconfig\n", "")
            self.assertFalse(source.start())
            self.assertEqual(source.snapshot(), "waiting")
            run.return_value = subprocess.CompletedProcess([], 0, "human-centered-computing/NextConfig\n", "")
            self.assertTrue(source.available())
            self.assertTrue(source.available())
            self.assertEqual(run.call_count, 2)
