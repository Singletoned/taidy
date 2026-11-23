"""Regression tests for Git ignore discovery."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from taidy.cli import discover_files_in_directory


class TestGitFailures(unittest.TestCase):
    def test_git_failures_are_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / ".git").mkdir()
            failures = [
                subprocess.CompletedProcess([], 128, "", "fatal: detected dubious ownership"),
                FileNotFoundError("git"),
                subprocess.TimeoutExpired("git", 10),
            ]
            for failure in failures:
                with self.subTest(failure=failure):
                    with patch("taidy.cli.subprocess.run") as run:
                        if isinstance(failure, Exception):
                            run.side_effect = failure
                        else:
                            run.return_value = failure
                        with self.assertRaisesRegex(RuntimeError, "git status --ignored"):
                            discover_files_in_directory(directory)

    def test_non_git_directory_does_not_run_git(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("taidy.cli.find_git_root", return_value=None):
                with patch("taidy.cli.subprocess.run") as run:
                    discover_files_in_directory(directory)
                    run.assert_not_called()
