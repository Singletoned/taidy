"""Regression tests for Git ignore discovery."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from taidy.cli import discover_files_in_directory


class TestGitConfiguration(unittest.TestCase):
    def test_untracked_files_configuration_does_not_hide_ignored_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
            (root / "out").mkdir()
            (root / "out" / "a.py").write_text("pass\n")
            (root / ".gitignore").write_text("out/\n")
            config = root / "global-config"
            config.write_text("[status]\n    showUntrackedFiles = no\n")
            with patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(config)}):
                self.assertNotIn(str(root / "out" / "a.py"), discover_files_in_directory(directory))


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
