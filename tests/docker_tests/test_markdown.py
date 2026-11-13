"""Docker-based tests for Markdown linting and formatting."""

from tests.docker_tests.base import DockerTestCase


class TestMarkdown(DockerTestCase):
    """Test Markdown file handling with Prettier and missing tools."""

    def assert_prettier_used(self, command):
        exit_code, result = self.run_taidy_result("node18", command, ["poorly_formatted.md"])
        self.assertEqual(result["files_processed"], 1)
        self.assertIn("prettier", result["tools_used"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(result["errors"], [])

    def test_format_with_prettier(self):
        self.assert_prettier_used("format poorly_formatted.md")

    def test_lint_with_prettier(self):
        self.assert_prettier_used("lint poorly_formatted.md")

    def test_both_with_prettier(self):
        self.assert_prettier_used("poorly_formatted.md")

    def test_no_prettier_reports_unavailable_coverage(self):
        exit_code, result = self.run_taidy_result(
            "minimal", "poorly_formatted.md", ["poorly_formatted.md"]
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual(result["files_processed"], 0)
        self.assertEqual(result["unavailable"], [".md: lint, format (1 file)"])
        self.assertEqual(len(result["not_checked"]), 1)
