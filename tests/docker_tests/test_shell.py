"""Docker-based tests for shell file linting and formatting."""

from tests.docker_tests.base import DockerTestCase


class TestShell(DockerTestCase):
    """Test shell handling with shellcheck, shfmt, and beautysh."""

    def assert_tools_used(self, command, sample, tools):
        exit_code, result = self.run_taidy_result("shell-tools", command, [sample])
        self.assertEqual(result["files_processed"], 1)
        self.assertEqual(exit_code, 0)
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["errors"], [])
        for tool in tools:
            self.assertIn(tool, result["tools_used"])

    def test_shellcheck_and_shfmt(self):
        self.assert_tools_used(
            "poorly_formatted.sh", "poorly_formatted.sh", ["shfmt", "shellcheck"]
        )

    def test_shellcheck_lint_only(self):
        self.assert_tools_used("lint poorly_formatted.sh", "poorly_formatted.sh", ["shellcheck"])

    def test_shfmt_format_only(self):
        self.assert_tools_used("format poorly_formatted.sh", "poorly_formatted.sh", ["shfmt"])

    def test_bash_file(self):
        self.assert_tools_used(
            "poorly_formatted.bash", "poorly_formatted.bash", ["shfmt", "shellcheck"]
        )

    def test_zsh_file(self):
        self.assert_tools_used(
            "poorly_formatted.zsh", "poorly_formatted.zsh", ["shfmt", "shellcheck"]
        )
