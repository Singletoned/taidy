"""Docker-based tests for TOML formatting."""

import tempfile
from pathlib import Path

from tests.docker_tests.base import DockerTestCase


class TestToml(DockerTestCase):
    def test_format_trailing_comment_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "m.toml"
            path.write_text(
                '[a]\n# comment\nwork_model = "x"\n'
                'review_model = "openai-codex/gpt-6.1-terra" '
                "# default for review sessions when the command has no model\n"
            )
            code, result = self.run_taidy_result(
                "python311-tombi", "format m.toml", working_directory=root
            )
            self.assertEqual(code, 0)
            self.assertIn("tombi", result["tools_used"])
            self.assertIn('"  # default', path.read_text())
