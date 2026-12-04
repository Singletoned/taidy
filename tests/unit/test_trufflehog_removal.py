import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hypothesis import given, settings
from hypothesis import strategies as st

from taidy.cli import Mode, discover_files_in_directory, process_files


class TestTrufflehogRemoval(unittest.TestCase):
    @settings(deadline=None, max_examples=30)
    @given(
        st.sets(
            st.sampled_from(
                ["a.py", "b.md", "a.txt", "b.xml", "c.sql", "d.log", ".env.local", "nested/a.txt"]
            ),
            min_size=1,
        )
    )
    def test_availability_does_not_change_results(self, names):
        with tempfile.TemporaryDirectory() as directory:
            for name in names:
                path = Path(directory) / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("", encoding="utf-8")

            def run(present):
                with patch(
                    "taidy.cli.is_command_available",
                    side_effect=lambda cmd: present if cmd == "trufflehog" else True,
                ), patch("taidy.cli._mdformat_on_path_has_plugins", return_value=True), patch(
                    "taidy.cli.execute_batched_command", return_value=0
                ) as execute:
                    discovered = discover_files_in_directory(directory)
                    results = [
                        process_files([directory], mode).to_dict()
                        for mode in (Mode.LINT, Mode.FORMAT, Mode.BOTH)
                    ]
                    return discovered, results, execute.call_args_list

            self.assertEqual(run(False), run(True))

    def test_directory_does_not_dispatch_security_adapter(self):
        with patch("taidy.cli.Path.read_bytes", return_value=b""), patch(
            "taidy.cli.os.path.isdir", return_value=True
        ), patch("taidy.cli.os.path.exists", return_value=True), patch(
            "taidy.cli.discover_files_in_directory", return_value=[".env.local", "x.sql", "x.txt"]
        ), patch(
            "taidy.cli.is_command_available", side_effect=lambda cmd: cmd == "trufflehog"
        ), patch("taidy.cli.execute_batched_command", return_value=0) as execute:
            result = process_files(["fixture-directory"], Mode.LINT)
        self.assertNotIn("trufflehog", result.tools_used)
        execute.assert_not_called()
        self.assertEqual(
            result.not_checked,
            [
                ".env.local: no adapter for lint",
                "x.sql: no adapter for lint",
                "x.txt: no adapter for lint",
            ],
        )
