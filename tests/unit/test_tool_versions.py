import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from taidy import cli


class TestToolVersionWarnings(unittest.TestCase):
    @given(
        major=st.integers(0, 10),
        minor=st.integers(0, 20),
        patch_version=st.integers(0, 20),
        two_parts=st.booleans(),
        prefix=st.text(alphabet=st.characters(blacklist_categories=("Nd",)), max_size=20),
        suffix=st.text(max_size=20),
    )
    def test_versions(self, major, minor, patch_version, two_parts, prefix, suffix):
        version = f"{major}.{minor}" + ("" if two_parts else f".{patch_version}")
        warning = cli.tool_version_warning("mbake", prefix + version + " " + suffix)
        actual = (major, minor, 0 if two_parts else patch_version)
        if actual < (1, 5, 0):
            self.assertIsNotNone(warning)
            for text in ("mbake", version, "1.5.0", "final newline"):
                self.assertIn(text, warning)
        else:
            self.assertIsNone(warning)

    def test_missing_version(self):
        self.assertIn("could not check", cli.tool_version_warning("mbake", "unknown"))


class TestToolVersionCheckInRun(unittest.TestCase):
    def run_case(self, name, version_result, dry_run=False):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / name
            path.write_text("original\n")
            calls = []

            def run(args, **kwargs):
                calls.append(args)
                if args[1:] == ["--version"]:
                    if isinstance(version_result, Exception):
                        raise version_result
                    return subprocess.CompletedProcess(args, 0, version_result, "")
                if name == "Makefile" and path.read_text() == "original\n":
                    path.write_text("formatted\n")
                return subprocess.CompletedProcess(args, 0, "", "")

            with patch(
                "taidy.cli.shutil.which",
                side_effect=lambda cmd: cmd if cmd in ("mbake", "ruff") else None,
            ), patch("taidy.cli.subprocess.run", side_effect=run), patch(
                "taidy.cli.logger.warning"
            ) as warning:
                result = cli.process_files([str(path)], cli.Mode.FORMAT, dry_run=dry_run)
            self.assertEqual(result.exit_code, 0)
            return calls, [call.args[0] for call in warning.call_args_list]

    def test_old_version_checked_once_across_passes(self):
        calls, warnings = self.run_case("Makefile", "mbake 1.4.6 New version available: v1.5.0")
        self.assertEqual(calls.count(["mbake", "--version"]), 1)
        self.assertEqual(sum(call[0] == "mbake" and "--version" not in call for call in calls), 2)
        self.assertEqual(len(warnings), 1)
        for text in ("mbake", "1.4.6", "1.5.0", "final newline"):
            self.assertIn(text, warnings[0])

    def test_failed_version_check_still_formats(self):
        calls, warnings = self.run_case("Makefile", OSError("failed"))
        self.assertTrue(any("could not check" in warning for warning in warnings))
        self.assertTrue(any(call[0] == "mbake" and "--version" not in call for call in calls))

    def test_dry_run_does_not_check(self):
        calls, _ = self.run_case("Makefile", "1.4.6", dry_run=True)
        self.assertEqual(calls, [])

    def test_unlisted_tool_does_not_check(self):
        calls, _ = self.run_case("example.py", "1.4.6")
        self.assertTrue(any(call[0] == "ruff" for call in calls))
        self.assertFalse(any("--version" in call for call in calls))
