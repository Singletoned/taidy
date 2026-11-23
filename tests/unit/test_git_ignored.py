"""Regression tests for Git ignore discovery."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hypothesis import example, given, strategies as st

from taidy.cli import discover_files_in_directory, is_git_ignored


components = st.sampled_from(["a", "b", "out", "output", "x y"])
paths = st.tuples(st.lists(components, min_size=0, max_size=2), components).map(
    lambda parts: "/".join(parts[0] + [parts[1] + ".py"])
)
entries = st.one_of(
    paths,
    paths.flatmap(
        lambda path: st.sampled_from(
            [path[: index + 1] for index, char in enumerate(path) if char == "/"] or ["a/"]
        )
    ),
)


class TestIgnoredMatching(unittest.TestCase):
    @given(paths, st.frozensets(entries))
    @example("output/a.py", frozenset({"out/"}))
    @example("a/out/a.py", frozenset({"out/"}))
    @example("out/a.py", frozenset({"out"}))
    @example("a/out/a.py", frozenset({"a/"}))
    def test_matching(self, path, ignored):
        prefixes = {path[: index + 1] for index, char in enumerate(path) if char == "/"}
        self.assertEqual(is_git_ignored(path, ignored), path in ignored or bool(prefixes & ignored))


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
