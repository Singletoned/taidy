"""Docker-based tests for Markdown linting and formatting."""

import subprocess
import tempfile
from pathlib import Path

from tests.docker_tests.base import DockerTestCase, build_environment


class TestMarkdown(DockerTestCase):
    """Test Markdown file handling with Prettier and missing tools."""

    def assert_prettier_used(self, command):
        exit_code, result = self.run_taidy_result("node18", command, ["poorly_formatted.md"])
        self.assertEqual(result["files_processed"], 1)
        self.assertIn("prettier", result["tools_used"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(result["errors"], [])

    def test_lint_reports_unformatted_filename(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "bad.md").write_text("# T\n- a\n")
            (root / "good.md").write_text("# T\n\n- a\n")
            code, stdout, stderr = self.run_taidy("node18", "lint bad.md", working_directory=root)
            self.assertNotEqual(code, 0)
            self.assertTrue(
                any(line.startswith("[warn] bad.md") for line in (stdout + stderr).splitlines())
            )
            code, stdout, stderr = self.run_taidy("node18", "lint good.md", working_directory=root)
            self.assertEqual(code, 0)
            self.assertNotIn("[warn]", stdout + stderr)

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

    def test_root_prettierignore_from_subdirectory(self):
        tag = build_environment("node18")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / ".git").mkdir()
            sub = root / "sub"
            sub.mkdir()
            ignore = root / ".prettierignore"
            ignore.write_text("sub/\n")
            bad = sub / "bad.md"
            original = b"# T\n- a\n"
            bad.write_bytes(original)

            def run(mode):
                return subprocess.run(
                    [
                        "docker",
                        "run",
                        "--rm",
                        "-v",
                        f"{root}:/tmp/workdir",
                        "-w",
                        "/tmp/workdir/sub",
                        tag,
                        "python3",
                        "-m",
                        "taidy",
                        mode,
                        "bad.md",
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )

            self.assertEqual(run("lint").returncode, 0)
            self.assertEqual(run("format").returncode, 0)
            self.assertEqual(bad.read_bytes(), original)
            ignore.unlink()
            self.assertNotEqual(run("lint").returncode, 0)
