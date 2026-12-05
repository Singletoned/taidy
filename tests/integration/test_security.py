import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from taidy.security import Finding, ScanError, format_summary


class SecurityIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2])}
        self.assertIsNotNone(shutil.which("bandit"), "bandit is required on PATH")

    def run_cli(self, *args, env=None):
        return subprocess.run(
            [sys.executable, "-m", "taidy", "security", *args],
            cwd=self.root,
            env=env or self.env,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_real_scan(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        (self.root / ".gitignore").write_text("ignored/\n")
        for name in ("app.py", ".venv/lib/dep.py", "ignored/x.py"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("eval(input())\n")
        (self.root / "broken.py").write_text("def !\n")
        result = self.run_cli("--json", ".")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(len(report["findings"]), 1)
        self.assertEqual(report["findings"][0]["rule"], "B307")
        self.assertTrue(report["findings"][0]["file"].endswith("app.py"))
        self.assertEqual(report["findings"][0]["line"], 1)
        self.assertEqual(len(report["errors"]), 1)
        self.assertTrue(report["errors"][0]["file"].endswith("broken.py"))
        result = self.run_cli(".")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = format_summary(
            [Finding(**item) for item in report["findings"]],
            [ScanError(**item) for item in report["errors"]],
        )
        self.assertEqual(result.stdout, expected + "\n")

    def isolated_env(self, script=None):
        fake = self.root / "bin"
        fake.mkdir(exist_ok=True)
        gitbin = self.root / "gitbin"
        gitbin.mkdir(exist_ok=True)
        if not (gitbin / "git").exists():
            (gitbin / "git").symlink_to(shutil.which("git"))
        if script is not None:
            bandit = fake / "bandit"
            bandit.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\" > marker\n" + script)
            bandit.chmod(0o755)
        cache = self.root / "cache"
        cache.mkdir(exist_ok=True)
        return {
            "PATH": str(fake) + os.pathsep + str(gitbin),
            "XDG_CACHE_HOME": str(cache),
            "PYTHONPATH": self.env["PYTHONPATH"],
        }

    def test_no_files_and_usage(self):
        env = self.isolated_env("echo called > marker\n")
        (self.root / "empty").mkdir()
        (self.root / ".venv").mkdir()
        (self.root / ".venv" / "x.py").touch()
        (self.root / "plain.txt").touch()
        for path in ("empty", ".", "plain.txt"):
            result = self.run_cli("--json", path, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), {"findings": [], "errors": []})
        self.assertFalse((self.root / "marker").exists())
        result = self.run_cli("--json", "missing-dir", env=env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing-dir", result.stderr)
        self.assertEqual(result.stdout, "")
        for args in ((), ("a", "b")):
            self.assertEqual(self.run_cli(*args, env=env).returncode, 2)

    def test_failures_and_arguments(self):
        (self.root / "src").mkdir()
        (self.root / "src" / "a.py").touch()
        (self.root / "src" / "b.py").touch()
        (self.root / "src" / "x.txt").touch()
        env = self.isolated_env()
        result = self.run_cli("src", env=env)
        self.assertEqual(result.returncode, 1)
        self.assertIn("uv tool install bandit", result.stderr)
        for script, expected in (
            ("echo out; echo err >&2; exit 2\n", ("exit code 2", "out", "err")),
            ("echo invalid; exit 1\n", ("exit code 1", "invalid")),
        ):
            env = self.isolated_env(script)
            result = self.run_cli("src", env=env)
            self.assertEqual(result.returncode, 1)
            for text in expected:
                self.assertIn(text, result.stderr)
            self.assertTrue((self.root / "marker").exists())
        env = self.isolated_env('echo \'{"results":[],"errors":[]}\'\nexit 1\n')
        result = self.run_cli("--json", "src", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.root / "marker").read_text().splitlines()
        self.assertEqual(args[:3], ["-f", "json", "-q"])
        self.assertEqual(sorted(args[3:]), ["src/a.py", "src/b.py"])
