"""Unit tests for linter execution logic."""

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

# Add the parent directory to the path to import taidy
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from hypothesis import given
from hypothesis import strategies as st

from taidy.cli import (
    MAX_FORMAT_PASSES,
    Mode,
    ProcessingResult,
    execute_batched_command,
    main,
    process_files,
)


class TestExecuteBatchedCommand(unittest.TestCase):
    """Test batched command execution functionality."""

    @patch("subprocess.run")
    @patch("taidy.cli.logger")
    def test_execute_batched_command_success(self, mock_logger, mock_subprocess):
        """Test successful batched command execution."""
        # Mock successful subprocess execution
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "Command output\n"
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        # Test command execution
        cmd_signature = ("ruff", ("check", "--quiet"))
        file_list = ["file1.py", "file2.py"]

        result = execute_batched_command(cmd_signature, file_list)

        # Should return success
        self.assertEqual(result, 0)

        # Should call subprocess with correct arguments
        mock_subprocess.assert_called_once_with(
            ["ruff", "check", "--quiet", "file1.py", "file2.py"],
            capture_output=True,
            text=True,
            env=os.environ,
            check=False,
        )

    @patch("subprocess.run")
    @patch("taidy.cli.logger")
    def test_execute_batched_command_failure(self, mock_logger, mock_subprocess):
        """Test failed batched command execution."""
        # Mock failed subprocess execution
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "Error message\n"
        mock_subprocess.return_value = mock_result

        cmd_signature = ("eslint", ("--format", "compact"))
        file_list = ["app.js"]

        result = execute_batched_command(cmd_signature, file_list)

        # Should return error code
        self.assertEqual(result, 1)

    @patch("subprocess.run")
    @patch("taidy.cli.logger")
    def test_execute_batched_command_not_found(self, mock_logger, mock_subprocess):
        """Test command not found scenario."""
        # Mock FileNotFoundError
        mock_subprocess.side_effect = FileNotFoundError("Command not found")

        cmd_signature = ("nonexistent", ("--help",))
        file_list = ["file.txt"]

        result = execute_batched_command(cmd_signature, file_list)

        # Should return command not found exit code
        self.assertEqual(result, 127)

        # Should log error
        mock_logger.error.assert_called_once()

    @patch("subprocess.run")
    @patch("taidy.cli.logger")
    def test_execute_batched_command_exception(self, mock_logger, mock_subprocess):
        """Test general exception handling."""
        # Mock general exception
        mock_subprocess.side_effect = OSError("General error")

        cmd_signature = ("tool", ("arg",))
        file_list = ["file.txt"]

        result = execute_batched_command(cmd_signature, file_list)

        # Should return general error code
        self.assertEqual(result, 1)

        # Should log error
        mock_logger.error.assert_called_once()

    @patch("subprocess.run")
    @patch("taidy.cli.logger")
    def test_execute_batched_command_deduplication(self, mock_logger, mock_subprocess):
        """Test file deduplication in batched commands."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        # Test with duplicate files
        cmd_signature = ("prettier", ("--write",))
        file_list = ["file1.js", "file2.js", "file1.js", "file3.js", "file2.js"]

        execute_batched_command(cmd_signature, file_list)

        # Should call with deduplicated files in original order
        mock_subprocess.assert_called_once_with(
            ["prettier", "--write", "file1.js", "file2.js", "file3.js"],
            capture_output=True,
            text=True,
            env=os.environ,
            check=False,
        )

    @patch("subprocess.run")
    @patch("taidy.cli.logger")
    def test_execute_batched_command_just_fmt_special(self, mock_logger, mock_subprocess):
        """Test special handling for 'just --fmt' command."""
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = ""
        mock_result.stderr = ""
        mock_subprocess.return_value = mock_result

        # Test just --fmt command (doesn't take file arguments)
        cmd_signature = ("just", ("--fmt", "--check"))
        file_list = ["Justfile"]

        execute_batched_command(cmd_signature, file_list)

        # Should call without file arguments
        mock_subprocess.assert_called_once_with(
            ["just", "--fmt", "--check"],
            capture_output=True,
            text=True,
            env=os.environ,
            check=False,
        )


class TestProcessFilesOrchestration(unittest.TestCase):
    """Test process-level command scheduling."""

    @given(
        rewrites=st.integers(min_value=0, max_value=MAX_FORMAT_PASSES),
        failures=st.lists(st.booleans(), min_size=MAX_FORMAT_PASSES, max_size=MAX_FORMAT_PASSES),
    )
    def test_lint_rewrites_converge(self, rewrites, failures):
        with tempfile.TemporaryDirectory() as directory:
            files = [str(Path(directory) / name) for name in ("a.py", "b.py")]
            for file in files:
                Path(file).write_text("initial\n")
            calls = []
            lint_count = 0

            def phase(batches, name):
                nonlocal lint_count
                batch_files = next(iter(batches.values()))
                calls.append((name, list(batch_files)))
                if name == "lint":
                    index = lint_count
                    lint_count += 1
                    if index < rewrites:
                        Path(files[0]).write_text(str(index))
                    return (1, ["lint failure"], set()) if failures[index] else (0, [], set())
                return 0, [], set()

            with patch("taidy.cli.is_command_available", return_value=True), patch(
                "taidy.cli._execute_command_phase", side_effect=phase
            ):
                result = process_files(files, Mode.BOTH)

            count = min(rewrites + 1, MAX_FORMAT_PASSES)
            self.assertEqual([f for name, f in calls if name == "lint"], [files] * count)
            self.assertEqual(
                [f for name, f in calls if name == "format"],
                [files] + [[files[0]]] * min(rewrites, MAX_FORMAT_PASSES - 1),
            )
            if rewrites == MAX_FORMAT_PASSES:
                self.assertEqual(result.exit_code, 1)
                self.assertIn(files[0], result.errors[0])
            else:
                self.assertEqual(result.exit_code, int(failures[count - 1]))
                self.assertEqual(result.errors, ["lint failure"] if failures[count - 1] else [])

    def test_reformat_failure_stops_lint(self):
        for unstable in (False, True):
            with self.subTest(unstable=unstable):
                self._check_reformat_failure(unstable)

    def _check_reformat_failure(self, unstable):
        with tempfile.TemporaryDirectory() as directory:
            file = str(Path(directory) / "a.py")
            Path(file).write_text("initial")
            calls = []

            def phase(batches, name):
                calls.append(name)
                if name == "lint" or (unstable and len(calls) > 2):
                    Path(file).write_text(Path(file).read_text() + "x")
                if name == "format" and len(calls) > 2 and not unstable:
                    return 7, ["format failure"], set()
                return 0, [], set()

            with patch("taidy.cli.is_command_available", return_value=True), patch(
                "taidy.cli._execute_command_phase", side_effect=phase
            ):
                result = process_files([file], Mode.BOTH)
            self.assertEqual(calls.count("lint"), 1)
            self.assertEqual(result.exit_code, 1 if unstable else 7)
            self.assertIn(file if unstable else "format failure", result.errors[0])

    @patch("taidy.cli._add_bootstrapped_paths")
    @patch("taidy.cli.setup_logging")
    @patch("taidy.cli.process_files")
    @patch("sys.argv", ["taidy", "app.py"])
    def test_default_output_summarizes_unavailable_groups_once(
        self, mock_process_files, mock_setup_logging, mock_add_paths
    ):
        del mock_setup_logging, mock_add_paths
        mock_process_files.return_value = ProcessingResult(
            files_processed=0,
            exit_code=0,
            tools_used=[],
            errors=[],
            not_checked=["app.py: no available tool for lint, format"],
            unavailable=[".py: lint, format (1 file)"],
        )
        stdout = io.StringIO()
        with redirect_stdout(stdout), self.assertRaises(SystemExit) as exit_error:
            main()

        self.assertEqual(exit_error.exception.code, 0)
        self.assertEqual(
            stdout.getvalue().splitlines(),
            [
                "Unavailable recognized file groups: .py: lint, format (1 file)",
                "Run `taidy suggest` for installation guidance.",
            ],
        )

    @patch("sys.argv", ["taidy", "suggest"])
    @patch("taidy.cli._add_bootstrapped_paths")
    @patch("taidy.cli.setup_logging")
    @patch("taidy.cli.process_files")
    @patch("taidy.cli.suggest_tools", return_value=0)
    def test_suggest_command_dispatches_without_processing_paths(
        self, mock_suggest, mock_process_files, mock_setup_logging, mock_add_paths
    ):
        del mock_setup_logging, mock_add_paths
        with patch("sys.stdout", new_callable=io.StringIO), self.assertRaises(SystemExit) as exc:
            main()

        self.assertEqual(exc.exception.code, 0)
        mock_suggest.assert_called_once_with(quiet=False)
        mock_process_files.assert_not_called()

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command")
    def test_default_mode_formats_before_linting(
        self, mock_execute, mock_exists, mock_isdir, mock_available
    ):
        """Default mode should not run formatter and linter batches concurrently."""
        calls = []

        def record_call(cmd_signature, file_list):
            calls.append(cmd_signature)
            return 0

        mock_execute.side_effect = record_call

        result = process_files(["app.py"], Mode.BOTH)

        self.assertEqual(result.exit_code, 0)
        self.assertEqual(calls[0], ("ruff", ("format", "--quiet")))
        self.assertEqual(calls[1], ("ruff", ("check", "--quiet")))

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command")
    def test_jinja_html_is_not_checked(self, mock_execute, mock_exists, mock_isdir, mock_available):
        """Jinja templates have no adapter and must not fall through to Prettier."""
        for mode in Mode:
            with self.subTest(mode=mode):
                mock_execute.reset_mock()

                result = process_files(["page.jinja.html"], mode)

                self.assertEqual(result.exit_code, 0)
                self.assertEqual(
                    result.not_checked, [f"page.jinja.html: no adapter for {mode.value}"]
                )
                mock_execute.assert_not_called()

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command")
    def test_failed_command_is_rerun_before_reporting_failure(
        self, mock_execute, mock_exists, mock_isdir, mock_available
    ):
        """Fix-capable tools should get one settling rerun before taidy fails."""
        mock_execute.side_effect = [1, 0]

        result = process_files(["app.py"], Mode.FORMAT)

        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.errors, [])
        self.assertEqual(mock_execute.call_count, 2)

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command")
    def test_linter_findings_remain_nonzero(
        self, mock_execute, mock_exists, mock_isdir, mock_available
    ):
        mock_execute.return_value = 1

        result = process_files(["app.py"], Mode.LINT)

        self.assertEqual(result.exit_code, 1)
        self.assertEqual(result.errors, ["ruff failed with exit code 1"])

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command")
    def test_default_mode_stops_if_formatting_still_fails(
        self, mock_execute, mock_exists, mock_isdir, mock_available
    ):
        """Linting should not run after a formatter fails its settling rerun."""
        mock_execute.side_effect = [1, 1]

        result = process_files(["app.py"], Mode.BOTH)

        self.assertEqual(result.exit_code, 1)
        self.assertEqual(result.errors, ["ruff failed with exit code 1"])
        self.assertEqual(mock_execute.call_count, 2)

    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.execute_batched_command")
    def test_formatting_retries_changed_files_until_stable(self, mock_execute, mock_available):
        """Formatters rerun files changed by a successful formatting pass."""
        del mock_available
        with tempfile.TemporaryDirectory() as directory:
            html_file = Path(directory) / "inline_style.html"
            html_file.write_text(
                '<!DOCTYPE html><html><body><div style="display:grid;'
                "grid-template-columns:minmax(0,1.5fr) minmax(0,1.2fr) "
                'minmax(0,0.9fr) 60px;gap:12px;padding:0 0 6px;font-size:13px">'
                "<span>Performer</span></div></body></html>"
            )
            stable_file = Path(directory) / "stable.html"
            stable_file.write_text("<p>unchanged</p>\n")
            calls = []

            def mutate_then_stabilize(cmd_signature, file_list):
                calls.append((cmd_signature, file_list))
                if len(calls) == 1:
                    html_file.write_text("first pass\n")
                elif len(calls) == 2:
                    html_file.write_text("second pass\n")
                return 0

            mock_execute.side_effect = mutate_then_stabilize

            result = process_files([str(html_file), str(stable_file)], Mode.FORMAT)

        self.assertEqual(result.exit_code, 0)
        self.assertEqual(
            [file_list for _cmd_signature, file_list in calls],
            [[str(html_file), str(stable_file)], [str(html_file)], [str(html_file)]],
        )

    @patch("taidy.cli.MAX_FORMAT_PASSES", 2)
    @patch("taidy.cli.logger")
    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.execute_batched_command")
    def test_formatting_fails_when_files_do_not_stabilize(
        self, mock_execute, mock_available, mock_logger
    ):
        """An endlessly changing file is reported as an infrastructure failure."""
        del mock_available
        with tempfile.TemporaryDirectory() as directory:
            html_file = Path(directory) / "inline_style.html"
            html_file.write_text("original\n")

            def always_mutate(cmd_signature, file_list):
                html_file.write_text(html_file.read_text() + "changed\n")
                return 0

            mock_execute.side_effect = always_mutate

            result = process_files([str(html_file)], Mode.FORMAT)

        self.assertEqual(result.exit_code, 1)
        self.assertEqual(mock_execute.call_count, 2)
        self.assertEqual(len(result.errors), 1)
        self.assertIn(str(html_file), result.errors[0])
        mock_logger.error.assert_called_once_with(result.errors[0])

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.discover_files_in_directory", return_value=["src/app.py"])
    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.os.path.isdir", return_value=True)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command")
    def test_directory_tools_receive_only_discovered_files(
        self, mock_execute, mock_exists, mock_isdir, mock_available, mock_discover
    ):
        """Formatter traversal must not escape taidy's discovery policy."""
        mock_execute.return_value = 0

        result = process_files(["."], Mode.FORMAT)

        self.assertEqual(result.exit_code, 0)
        mock_execute.assert_called_once_with(("ruff", ("format", "--quiet")), ["src/app.py"])

    @patch("taidy.cli.execute_batched_command")
    @patch("taidy.cli.is_command_available", return_value=True)
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.os.path.islink", return_value=True)
    def test_symbolic_link_input_is_skipped(
        self, mock_islink, mock_exists, mock_isdir, mock_available, mock_execute
    ):
        """A symlink input must not cause taidy to edit or lint its target."""
        del mock_islink, mock_exists, mock_isdir, mock_available

        result = process_files(["linked.py"], Mode.BOTH)

        self.assertEqual(result.files_processed, 0)
        self.assertEqual(result.not_checked, [])
        mock_execute.assert_not_called()

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    def test_unknown_file_is_not_checked_without_failure(self, mock_exists, mock_isdir):
        """Unsupported inputs are reported, rather than treated as tool failures."""
        del mock_exists, mock_isdir

        result = process_files(["mr.flibble"], Mode.BOTH)

        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.files_processed, 0)
        self.assertEqual(result.not_checked, ["mr.flibble: no adapter for both"])
        self.assertEqual(result.to_dict()["not_checked"], result.not_checked)

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.is_command_available", return_value=False)
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    def test_recognized_file_without_tools_is_not_checked_without_failure(
        self, mock_exists, mock_isdir, mock_available
    ):
        """Recognized files remain successful best-effort outcomes when tools are absent."""
        del mock_exists, mock_isdir, mock_available

        result = process_files(["app.py"], Mode.BOTH)

        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.files_processed, 0)
        self.assertEqual(result.not_checked, ["app.py: no available tool for lint, format"])
        self.assertEqual(result.unavailable, [".py: lint, format (1 file)"])


if __name__ == "__main__":
    unittest.main()
