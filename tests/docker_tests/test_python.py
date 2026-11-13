"""Docker-based tests for Python linting and formatting."""

from tests.docker_tests.base import DockerTestCase


class TestPythonLint(DockerTestCase):
    """Test Python linting with PATH, uvx, and Black candidates."""

    def assert_python_tool(self, env_name, command, tool):
        exit_code, result = self.run_taidy_result(env_name, command, ["poorly_formatted.py"])
        self.assertEqual(result["files_processed"], 1)
        self.assertIn(tool, result["tools_used"])
        self.assertEqual(exit_code, result["exit_code"])

    def test_lint_with_ruff(self):
        self.assert_python_tool("python311", "lint poorly_formatted.py", "ruff")

    def test_lint_with_uv_fallback(self):
        self.assert_python_tool("python311-uv", "lint poorly_formatted.py", "uvx")

    def test_lint_with_black_fallback(self):
        self.assert_python_tool("python311-black", "lint poorly_formatted.py", "black")


class TestPythonFormat(DockerTestCase):
    """Test Python formatting with PATH, uvx, and Black candidates."""

    def assert_python_tool(self, env_name, command, tool):
        exit_code, result = self.run_taidy_result(env_name, command, ["poorly_formatted.py"])
        self.assertEqual(result["files_processed"], 1)
        self.assertIn(tool, result["tools_used"])
        self.assertEqual(exit_code, result["exit_code"])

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
        self.assertEqual(result["files_processed"], 1)
        self.assertIn(tool, result["tools_used"])
        self.assertEqual(exit_code, result["exit_code"])

    def test_both_with_ruff(self):
        self.assert_python_tool("python311", "ruff")

    def test_both_with_uv_fallback(self):
        self.assert_python_tool("python311-uv", "uvx")

    def test_both_with_black_fallback(self):
        self.assert_python_tool("python311-black", "black")
