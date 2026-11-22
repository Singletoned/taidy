"""Docker-based tests for Python linting and formatting."""

from tests.docker_tests.base import DockerTestCase


def assert_successful_result(test_case, exit_code, result, tool):
    """Require a successful operation and verify which tool performed it."""
    test_case.assertEqual(result["files_processed"], 1)
    test_case.assertIn(tool, result["tools_used"])
    test_case.assertEqual(exit_code, 0)
    test_case.assertEqual(result["exit_code"], 0)
    test_case.assertEqual(result["errors"], [])


class TestPythonLint(DockerTestCase):
    """Test Python linting with PATH, uvx, and Black candidates."""

    def assert_python_tool(self, env_name, command, tool):
        exit_code, result = self.run_taidy_result(env_name, command, ["poorly_formatted.py"])
        assert_successful_result(self, exit_code, result, tool)

    def test_lint_with_ruff(self):
        self.assert_python_tool("python311", "lint poorly_formatted.py", "ruff")

    def test_lint_prefers_python_to_uv_fallback(self):
        self.assert_python_tool("python311-uv", "lint poorly_formatted.py", "python")

    def test_lint_with_black_fallback(self):
        self.assert_python_tool("python311-black", "lint poorly_formatted.py", "black")


class TestPythonFormat(DockerTestCase):
    """Test Python formatting with PATH, uvx, and Black candidates."""

    def assert_python_tool(self, env_name, command, tool):
        exit_code, result = self.run_taidy_result(env_name, command, ["poorly_formatted.py"])
        assert_successful_result(self, exit_code, result, tool)

    def test_format_with_ruff(self):
        self.assert_python_tool("python311", "format poorly_formatted.py", "ruff")

    def test_format_with_uv_fallback(self):
        self.assert_python_tool("python311-uv", "format poorly_formatted.py", "uvx")

    def test_format_with_black_fallback(self):
        self.assert_python_tool("python311-black", "format poorly_formatted.py", "black")


class TestPythonLintFormat(DockerTestCase):
    """Test default mode (both lint and format) for Python."""

    def assert_python_tool(self, env_name, tool):
        exit_code, result = self.run_taidy_result(
            env_name, "poorly_formatted.py", ["poorly_formatted.py"]
        )
        assert_successful_result(self, exit_code, result, tool)

    def test_both_with_ruff(self):
        self.assert_python_tool("python311", "ruff")

    def test_both_with_uv_fallback(self):
        self.assert_python_tool("python311-uv", "uvx")

    def test_both_with_black_fallback(self):
        self.assert_python_tool("python311-black", "black")
