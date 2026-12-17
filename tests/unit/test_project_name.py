"""Check the project's spelling across tracked text files."""

import subprocess
import unittest
from pathlib import Path


class TestProjectName(unittest.TestCase):
    def test_project_name_is_lowercase(self):
        root = Path(__file__).resolve().parents[2]
        result = subprocess.run(
            [
                "git",
                "grep",
                "-I",
                "-n",
                "-w",
                "-e",
                "T" + "aidy",
                "-e",
                "t" + "AIdy",
                "--",
                ":!chitty",
                ":!tests/sample_files",
            ],
            cwd=root,
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertIn(result.returncode, (0, 1), result.stderr)
        self.assertEqual(result.returncode, 1, result.stdout)
