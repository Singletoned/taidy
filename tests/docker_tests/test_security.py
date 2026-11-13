"""Docker-based tests for security scanning with trufflehog.

Ported from features/security.feature.
"""

from tests.docker_tests.base import DockerTestCase


class TestSecurity(DockerTestCase):
    """Test trufflehog security scanning integration."""

    def test_trufflehog_detects_secrets(self):
        """Trufflehog detects secrets in a Python file."""
        exit_code, result = self.run_taidy_result(
            "python311-trufflehog", "lint .", ["with_secret.py"]
        )
        self.assertIn("trufflehog", result["tools_used"])
        self.assertEqual(exit_code, 183)
        self.assertEqual(result["exit_code"], 183)
        self.assertTrue(result["errors"])

    def test_trufflehog_scans_directory(self):
        """Trufflehog scans a directory for secrets."""
        exit_code, result = self.run_taidy_result(
            "python311-trufflehog",
            "lint .",
            ["poorly_formatted.py"],
        )
        self.assertIn("trufflehog", result["tools_used"])
        self.assertGreaterEqual(result["files_processed"], 1)
        self.assertEqual(result["errors"], [])
        self.assertEqual(exit_code, 0)
        self.assertEqual(result["exit_code"], 0)

    def test_no_trufflehog_no_security_output(self):
        """When trufflehog is not installed, no security scanning occurs."""
        exit_code, stdout, stderr = self.run_taidy(
            "python311", "lint with_secret.py", ["with_secret.py"]
        )
        output = stdout + stderr
        self.assertOutputNotContains(output, "trufflehog")
        self.assertEqual(exit_code, 0)
