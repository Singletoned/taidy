"""Regression tests for Git ignore discovery."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hypothesis import example, given, settings
from hypothesis import strategies as st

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


class TestGitRepository(unittest.TestCase):
    @settings(max_examples=25, deadline=None)
    @given(
        st.sets(paths, max_size=8),
        st.sets(paths, max_size=8),
        st.sets(st.sampled_from(["out/", "a/out/", "a/b/", "x y/", "a.py", "b/*.py"])),
    )
    @example({"out/a.py"}, set(), {"out/"})
    @example({"x y/a.py"}, set(), {"x y/"})
    @example({"a/out/a.py"}, set(), {"a/out/"})
    def test_discovery_matches_git(self, files, committed, patterns):
        tracked = files & committed
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", directory], check=True, capture_output=True)
            for name in files:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("pass\n")
            for name in tracked:
                subprocess.run(["git", "add", "--", name], cwd=root, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=t",
                    "-c",
                    "user.email=t@t",
                    "-c",
                    "commit.gpgsign=false",
                    "commit",
                    "--allow-empty",
                    "-m",
                    "test",
                ],
                cwd=root,
                check=True,
                capture_output=True,
            )
            (root / ".gitignore").write_text("\n".join(sorted(patterns)) + "\n")
            status = subprocess.run(
                ["git", "status", "--ignored", "--porcelain=v1", "-z", "--untracked-files=all"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
            ignored = {entry[3:] for entry in status.split("\0") if entry.startswith("!! ")}
            expected = sorted(str(root / name) for name in files if name not in ignored)
            self.assertEqual(sorted(discover_files_in_directory(directory)), expected)
            if (root / "a").is_dir():
                self.assertEqual(
                    sorted(discover_files_in_directory(str(root / "a"))),
                    [name for name in expected if name.startswith(str(root / "a") + "/")],
                )


class TestTaidyIgnore(unittest.TestCase):
    def test_absent_taidyignore_preserves_discovery(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / ".gitignore").write_text("ignored.py\n")
            (root / "ignored.py").write_text("pass\n")
            (root / "app.py").write_text("pass\n")
            self.assertEqual(discover_files_in_directory(directory), [str(root / "app.py")])

    def test_root_patterns_apply_inside_nested_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            nested = root / "nested"
            nested.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=nested, check=True)
            (root / ".taidyignore").write_text("*.py\n!keep.py\n")
            (nested / "bad.py").write_text("pass\n")
            (nested / "keep.py").write_text("pass\n")
            self.assertEqual(discover_files_in_directory(directory), [str(nested / "keep.py")])

    def test_taidyignore_git_failure_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".git").mkdir()
            (root / ".taidyignore").write_text("*.py\n")
            (root / "app.py").write_text("pass\n")
            failure = subprocess.CompletedProcess([], 128, "", "cannot read ignore file")
            success = subprocess.CompletedProcess([], 0, "", "")
            with patch(
                "taidy.cli.subprocess.run",
                side_effect=[success, success, failure],
            ), self.assertRaisesRegex(
                RuntimeError, "git .*check-ignore.*128.*cannot read ignore file"
            ):
                discover_files_in_directory(directory)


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
                with self.subTest(failure=failure), patch("taidy.cli.subprocess.run") as run:
                    if isinstance(failure, Exception):
                        run.side_effect = failure
                    else:
                        run.return_value = failure
                    with self.assertRaisesRegex(RuntimeError, "git status --ignored") as error:
                        discover_files_in_directory(directory)
                    command = run.call_args.args[0]
                    self.assertIn(" ".join(command), str(error.exception))
                    if not isinstance(failure, Exception):
                        self.assertIn("128", str(error.exception))
                        self.assertIn("fatal: detected dubious ownership", str(error.exception))

    def test_non_git_directory_does_not_run_git(self):
        with tempfile.TemporaryDirectory() as directory, patch(
            "taidy.cli.find_git_root", return_value=None
        ), patch("taidy.cli.subprocess.run") as run:
            discover_files_in_directory(directory)
            run.assert_not_called()
