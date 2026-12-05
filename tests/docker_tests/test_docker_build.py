"""Docker-based tests for the production Dockerfile."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from taidy.cli import ADAPTER_MANIFEST
from tests.docker_tests.base import PROJECT_ROOT

IMAGE_TAG = "taidy:test-build"


@unittest.skipUnless(shutil.which("docker"), "Docker not available")
class TestDockerBuild(unittest.TestCase):
    """Build and validate the exact image users receive."""

    @classmethod
    def setUpClass(cls):
        result = subprocess.run(
            ["docker", "build", "-t", IMAGE_TAG, "."],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        if result.returncode:
            raise RuntimeError(f"Docker build failed:\n{result.stderr}")

    def test_security_finds_eval(self):
        with tempfile.TemporaryDirectory() as workspace:
            shutil.copy(PROJECT_ROOT / "tests/sample_files/insecure_eval.py", workspace)
            result = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "-v",
                    f"{workspace}:/workspace",
                    "-w",
                    "/workspace",
                    IMAGE_TAG,
                    "--json",
                    "security",
                    ".",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("B307", [item["rule"] for item in json.loads(result.stdout)["findings"]])

    def test_git_ignored_directory_on_mounted_workspace(self):
        config = subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--entrypoint",
                "git",
                IMAGE_TAG,
                "config",
                "--system",
                "--get-all",
                "safe.directory",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("*", config.stdout.splitlines())
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            subprocess.run(["git", "init", workspace], check=True, capture_output=True)
            (root / "src").mkdir()
            (root / "src" / "c.py").write_text("print('hello')\n")
            (root / "output").mkdir()
            (root / "output" / "a.py").write_text("pass\n")
            (root / ".gitignore").write_text("output/\n")
            subprocess.run(["git", "add", "src/c.py"], cwd=root, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=t",
                    "-c",
                    "user.email=t@t",
                    "-c",
                    "commit.gpgsign=false",
                    "commit",
                    "-m",
                    "test",
                ],
                cwd=root,
                check=True,
                capture_output=True,
            )
            result = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "-v",
                    f"{workspace}:/workspace",
                    "-w",
                    "/workspace",
                    IMAGE_TAG,
                    "--dry-run",
                    "lint",
                    ".",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("src/c.py", result.stdout)
            self.assertNotIn("output/a.py", result.stdout)

    def test_docker_json_stdout(self):
        with tempfile.TemporaryDirectory() as workspace:
            Path(workspace, "unknown.flibble").touch()
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "taidy",
                    "docker",
                    "--image",
                    IMAGE_TAG,
                    "--json",
                    "unknown.flibble",
                ],
                cwd=workspace,
                env={**os.environ, "PYTHONPATH": str(PROJECT_ROOT)},
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout)["not_checked"], ["unknown.flibble: no adapter for both"]
        )

    def test_dockerfile_entrypoint_runs_taidy(self):
        """The image entrypoint invokes the packaged Taidy CLI."""
        result = subprocess.run(
            ["docker", "run", "--rm", IMAGE_TAG, "--version"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("taidy", result.stdout.lower())

    def test_docker_image_contains_manifest_tools(self):
        """Every Docker-supported manifest suggestion is executable in the image."""
        for selector, adapter in ADAPTER_MANIFEST.items():
            if adapter.docker_status != "supported":
                continue
            for tool in adapter.suggestion_tools:
                with self.subTest(selector=selector, tool=tool):
                    result = subprocess.run(
                        [
                            "docker",
                            "run",
                            "--rm",
                            "--entrypoint",
                            "sh",
                            IMAGE_TAG,
                            "-c",
                            f"command -v {tool}",
                        ],
                        capture_output=True,
                        text=True,
                        timeout=30,
                        check=False,
                    )
                    self.assertEqual(
                        result.returncode,
                        0,
                        f"{selector} requires {tool}, but it is absent from the Docker image:\n"
                        f"{result.stderr}",
                    )

    def test_docker_image_reports_unsupported_files_in_json(self):
        """JSON reports an existing unsupported file as not checked without failing."""
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            workspace.joinpath("unknown.flibble").write_text("content\n")
            result = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "-v",
                    f"{workspace}:/workspace",
                    "-w",
                    "/workspace",
                    IMAGE_TAG,
                    "--json",
                    "unknown.flibble",
                ],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout)["not_checked"],
            ["unknown.flibble: no adapter for both"],
        )

    def test_docker_image_dry_run_does_not_modify_files(self):
        """Dry runs expose selected commands without changing the mounted workspace."""
        source = "value=1\n"
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            source_path = workspace / "example.py"
            source_path.write_text(source)
            result = subprocess.run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "-v",
                    f"{workspace}:/workspace",
                    "-w",
                    "/workspace",
                    IMAGE_TAG,
                    "--dry-run",
                    "example.py",
                ],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            contents_after_run = source_path.read_text()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ruff format --quiet example.py", result.stdout)
        self.assertIn("ruff check --quiet example.py", result.stdout)
        self.assertEqual(contents_after_run, source)

    def test_docker_image_lints_github_workflows_with_actionlint(self):
        """The image runs actionlint itself on workflows, and it accepts Taidy's arguments."""
        available = subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--entrypoint",
                "sh",
                IMAGE_TAG,
                "-c",
                "command -v actionlint",
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(available.returncode, 0, "actionlint is absent from the Docker image")

        workflow = (
            "on: push\n"
            "jobs:\n"
            "  build:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - run: echo hi\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            workflow_path = workspace / ".github" / "workflows" / "ci.yml"
            workflow_path.parent.mkdir(parents=True)
            workflow_path.write_text(workflow)
            docker_run = ["docker", "run", "--rm", "-v", f"{workspace}:/workspace"]
            docker_run += ["-w", "/workspace", IMAGE_TAG]
            dry_run = subprocess.run(
                docker_run + ["--dry-run", "lint", ".github/workflows/ci.yml"],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            result = subprocess.run(
                docker_run + ["lint", ".github/workflows/ci.yml"],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )

        self.assertEqual(dry_run.returncode, 0, dry_run.stderr)
        self.assertIn("actionlint", dry_run.stdout)
        output = result.stdout + result.stderr
        self.assertNotIn("flag provided but not defined", output)
        self.assertEqual(result.returncode, 0, output)
