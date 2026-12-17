import re
import subprocess
import sys
import unittest
from pathlib import Path

import taidy
import taidy.cli

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = "A conservative linter/formatter for AI-agent and developer workflows"


class TestProjectMetadata(unittest.TestCase):
    def test_summary_and_author(self):
        project = (ROOT / "pyproject.toml").read_text(encoding="utf-8").split("[project.urls]")[0]
        description = re.search(r'^description\s*=\s*"([^"]+)"', project, re.MULTILINE)
        authors = re.search(
            r'^authors\s*=\s*\[\{\s*name\s*=\s*"([^"]+)"\s*\}\]', project, re.MULTILINE
        )
        self.assertIsNotNone(description)
        self.assertIsNotNone(authors)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        intro = next(p for p in readme.split("\n\n")[1:] if not p.lstrip().startswith("[!["))
        first_sentence = intro.split(".", 1)[0]
        help_output = subprocess.run(
            [sys.executable, "-m", "taidy", "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.splitlines()[0]
        copies = {
            "pyproject.toml": description.group(1),
            "taidy.__description__": taidy.__description__,
            "README.md": first_sentence,
        }
        for name, value in copies.items():
            with self.subTest(copy=name):
                self.assertEqual(value, SUMMARY)
        self.assertEqual(help_output, "taidy - " + SUMMARY)
        self.assertEqual(taidy.__doc__, "taidy - " + SUMMARY + ".")
        self.assertEqual(taidy.cli.__doc__, "taidy CLI - " + SUMMARY + ".")
        self.assertEqual(authors.group(1), "Ed Singleton")
        self.assertEqual(taidy.__author__, "Ed Singleton")
