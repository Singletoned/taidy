import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ConflictMarkerIntegrationTests(unittest.TestCase):
    def test_lint_reports_markers_and_preserves_json(self):
        with tempfile.TemporaryDirectory() as directory:
            py = Path(directory) / "test.py"
            other = Path(directory) / "notes.flibble"
            markdown = Path(directory) / "heading.md"
            py.write_text("one\ntwo\n" + "<" * 7 + " HEAD\n")
            other.write_text("<" * 7 + " HEAD\n")
            markdown.write_text("heading\n" + "=" * 7 + "\n")
            for path, line in ((py, 3), (other, 1)):
                finding = f"{path}:{line}: conflict marker"
                for json_flag in ([], ["--json"]):
                    result = subprocess.run(
                        [sys.executable, "-m", "taidy", "lint", *json_flag, str(path)],
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(finding, result.stderr)
                    if json_flag:
                        self.assertEqual(json.loads(result.stdout)["errors"], [finding])
            result = subprocess.run(
                [sys.executable, "-m", "taidy", "lint", "--json", str(markdown)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertFalse(
                any("conflict marker" in error for error in json.loads(result.stdout)["errors"])
            )
            self.assertNotIn(f"{markdown}:2: conflict marker", result.stderr)
