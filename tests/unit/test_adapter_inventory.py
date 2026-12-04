"""Characterization inventory for Taidy's pre-catalogue adapters.

This snapshot deliberately lives in tests until TASK-1.2 replaces the parallel
maps with a typed catalogue. It prevents that refactor from silently dropping
an existing selector or changing the command fallback order.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from taidy import cli
from taidy.cli import (
    ADAPTER_CATALOGUE,
    ADAPTER_MANIFEST,
    FORMATTER_MAP,
    LINTER_MAP,
    Mode,
    get_tool_suggestions,
    mdformat_has_plugins,
    prettier_ignore_args,
    process_files,
)


@dataclass(frozen=True)
class AdapterInventory:
    """Expected current behavior for one selector before catalogue extraction."""

    linters: tuple[str, ...]
    formatters: tuple[str, ...]
    docker_status: str
    setup_status: str


# Docker status describes the current Dockerfile, not a future support promise:
# - supported: the adapter has a usable installed fallback in the current image.
# - conditional: the image's installation of a required tool may be skipped.
# - unavailable: the image lacks a required tool.
# Setup status describes current `suggest` behavior, not the future `setup` command:
# - suggestion-only: `get_tool_suggestions()` has installation advice.
# - not-suggested: no current installation recommendation exists.
ADAPTER_INVENTORY: dict[str, AdapterInventory] = {
    ".py": AdapterInventory(
        ("ruff", "black", "flake8", "pylint", "python", "uvx"),
        ("ruff", "black", "uvx"),
        "supported",
        "suggestion-only",
    ),
    ".js": AdapterInventory(
        ("eslint", "prettier", "node"), ("prettier",), "supported", "suggestion-only"
    ),
    ".jsx": AdapterInventory(("eslint", "prettier"), ("prettier",), "supported", "suggestion-only"),
    ".ts": AdapterInventory(
        ("eslint", "tsc", "prettier"), ("prettier",), "supported", "suggestion-only"
    ),
    ".tsx": AdapterInventory(
        ("eslint", "tsc", "prettier"), ("prettier",), "supported", "suggestion-only"
    ),
    ".json": AdapterInventory(("prettier",), ("prettier",), "supported", "suggestion-only"),
    ".css": AdapterInventory(("prettier",), ("prettier",), "supported", "suggestion-only"),
    ".scss": AdapterInventory(("prettier",), ("prettier",), "supported", "suggestion-only"),
    ".html": AdapterInventory(("prettier",), ("prettier",), "supported", "suggestion-only"),
    ".md": AdapterInventory(
        ("mdformat", "uvx"), ("mdformat", "uvx"), "supported", "suggestion-only"
    ),
    ".pug": AdapterInventory((), ("node",), "unavailable", "not-suggested"),
    ".go": AdapterInventory(("gofmt",), ("gofmt",), "supported", "suggestion-only"),
    ".rs": AdapterInventory(("rustfmt",), ("rustfmt",), "supported", "suggestion-only"),
    ".rb": AdapterInventory(("rubocop",), ("rubocop",), "supported", "suggestion-only"),
    ".php": AdapterInventory(("php-cs-fixer",), ("php-cs-fixer",), "supported", "suggestion-only"),
    ".sh": AdapterInventory(
        ("shellcheck", "beautysh"), ("shfmt", "beautysh"), "supported", "suggestion-only"
    ),
    ".bash": AdapterInventory(
        ("shellcheck", "beautysh"), ("shfmt", "beautysh"), "supported", "suggestion-only"
    ),
    ".zsh": AdapterInventory(
        ("shellcheck", "beautysh"), ("shfmt", "beautysh"), "supported", "suggestion-only"
    ),
    ".yaml": AdapterInventory(
        ("yamllint", "prettier"), ("prettier",), "supported", "suggestion-only"
    ),
    ".yml": AdapterInventory(
        ("yamllint", "prettier"), ("prettier",), "supported", "suggestion-only"
    ),
    ".toml": AdapterInventory(("tombi", "uvx"), ("tombi", "uvx"), "supported", "suggestion-only"),
    ".tf": AdapterInventory(
        ("terraform", "tflint"), ("terraform",), "supported", "suggestion-only"
    ),
    ".tfvars": AdapterInventory(
        ("terraform", "tflint"), ("terraform",), "supported", "suggestion-only"
    ),
    ".github-workflow": AdapterInventory(
        ("actionlint", "yamllint", "prettier"), ("prettier",), "conditional", "suggestion-only"
    ),
    "makefile": AdapterInventory((), ("mbake",), "unavailable", "suggestion-only"),
    "justfile": AdapterInventory((), ("just",), "supported", "suggestion-only"),
}

SELECTOR_PATHS = {
    ".github-workflow": ".github/workflows/ci.yml",
    "makefile": "Makefile",
    "justfile": "Justfile",
}


class TestAdapterInventory(unittest.TestCase):
    def test_prettier_editorconfig_args(self):
        self.assertEqual(cli.prettier_editorconfig_args(None), [])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            git = root / ".git"
            config = root / ".editorconfig"
            for git_file in (False, True):
                if git_file:
                    git.write_text("gitdir: elsewhere\n")
                else:
                    git.mkdir()
                for has_config in (False, True):
                    if has_config:
                        config.touch()
                    with self.subTest(git_file=git_file, has_config=has_config):
                        expected = ["--no-editorconfig"] if git_file and not has_config else []
                        self.assertEqual(cli.prettier_editorconfig_args(root), expected)
                    if has_config:
                        config.unlink()
                git.unlink() if git_file else git.rmdir()

    def test_prettier_commands_skip_editorconfig_in_worktree(self):
        original = Path.cwd()
        found = set()
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp).resolve()
                (root / ".git").write_text("gitdir: elsewhere\n")
                os.chdir(root)
                with patch(
                    "taidy.cli._ensure_prettier_pug_install",
                    return_value=(Path("/tmp/prettier.cjs"), Path("/tmp/plugin-pug.js")),
                ):
                    for name, mapping in (("lint", LINTER_MAP), ("format", FORMATTER_MAP)):
                        for selector, candidates in mapping.items():
                            for candidate in candidates:
                                tool, args = candidate.command(["a.md"])
                                if (
                                    tool == "prettier"
                                    or (tool == "bunx" and args[0] == "prettier")
                                    or selector == ".pug"
                                ):
                                    found.add((name, tool))
                                    with self.subTest(name=name, selector=selector, tool=tool):
                                        self.assertIn("--no-editorconfig", args)
                self.assertEqual(
                    found,
                    {
                        ("lint", "prettier"),
                        ("lint", "bunx"),
                        ("format", "prettier"),
                        ("format", "bunx"),
                        ("format", "node"),
                    },
                )
        finally:
            os.chdir(original)

    @given(
        st.booleans(),
        st.booleans(),
        st.sampled_from(["-", "_"]),
        st.sampled_from(["-", "_"]),
        st.integers(min_value=0),
        st.booleans(),
    )
    def test_mdformat_has_plugins(self, gfm, frontmatter, sep1, sep2, version, reverse):
        entries = [f"mdformat-gfm-alerts {version}.0", f"mdformat_frontmatter2 {version}.0"]
        if gfm:
            entries.append(f"mdformat{sep1}gfm {version}.1")
        if frontmatter:
            entries.append(f"mdformat{sep2}frontmatter {version}.2")
        if reverse:
            entries.reverse()
        output = f"mdformat {version}.0 (" + ", ".join(entries) + ")"
        self.assertEqual(mdformat_has_plugins(output), gfm and frontmatter)

    def test_mdformat_path_plugin_probe(self):
        from taidy.cli import _mdformat_on_path_has_plugins

        _mdformat_on_path_has_plugins.cache_clear()
        self.addCleanup(_mdformat_on_path_has_plugins.cache_clear)
        with patch("taidy.cli.is_command_available", return_value=False), patch(
            "taidy.cli.subprocess.run"
        ) as run:
            self.assertFalse(_mdformat_on_path_has_plugins())
            run.assert_not_called()
        _mdformat_on_path_has_plugins.cache_clear()
        with patch("taidy.cli.is_command_available", return_value=True), patch(
            "taidy.cli.subprocess.run"
        ) as run:
            run.return_value.stdout = "mdformat 1.0 (mdformat-gfm 1.0, mdformat_frontmatter 2.2)"
            self.assertTrue(_mdformat_on_path_has_plugins())
            self.assertTrue(_mdformat_on_path_has_plugins())
            run.assert_called_once_with(
                ["mdformat", "--version"], check=True, capture_output=True, text=True
            )

    def test_prettier_checks_report_warnings(self):
        found = set()
        for selector, candidates in LINTER_MAP.items():
            for candidate in candidates:
                tool, args = candidate.command(["a.yml"])
                if tool == "prettier" and "--check" in args:
                    found.add(selector)
                    with self.subTest(selector=selector):
                        self.assertEqual(args[args.index("--log-level") + 1], "warn")
                        self.assertNotIn("error", args)
        self.assertTrue({".json", ".ts", ".yml"} <= found)

    def test_prettier_ignore_paths(self):
        original = Path.cwd()
        checked = set()
        try:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp).resolve()
                (root / ".git").mkdir()
                sub = root / "x" / "y"
                sub.mkdir(parents=True)
                non_git = root / "non_git"
                non_git.mkdir()
                for cwd, expected in ((root, root), (sub, root), (non_git, non_git)):
                    os.chdir(cwd)
                    lookup = (
                        patch("taidy.cli.find_git_root", return_value=None)
                        if cwd == non_git
                        else patch(
                            "taidy.cli.find_git_root",
                            wraps=__import__("taidy.cli", fromlist=["find_git_root"]).find_git_root,
                        )
                    )
                    lookup.start()
                    self.addCleanup(lookup.stop)
                    for name, mapping in (("lint", LINTER_MAP), ("format", FORMATTER_MAP)):
                        for selector, candidates in mapping.items():
                            if selector == ".pug":
                                continue
                            for candidate in candidates:
                                tool, args = candidate.command(["a.yml"])
                                if tool == "prettier":
                                    checked.add((name, selector))
                                    self.assertEqual(
                                        args[-5:],
                                        prettier_ignore_args(expected) + ["a.yml"],
                                    )
                    lookup.stop()
                self.assertTrue(
                    {
                        ("lint", ".json"),
                        ("format", ".yml"),
                        ("lint", ".yml"),
                        ("lint", ".github-workflow"),
                    }
                    <= checked
                )
        finally:
            os.chdir(original)

    """Freeze current adapter selectors, command ordering, and support status."""

    def command_names(self, commands):
        with patch(
            "taidy.cli._ensure_prettier_pug_install",
            return_value=(Path("/tmp/prettier.cjs"), Path("/tmp/plugin-pug.js")),
        ):
            return tuple(command.command([])[0] for command in commands if command.runner != "bunx")

    def test_inventory_covers_every_configured_selector(self):
        configured_selectors = set(LINTER_MAP) | set(FORMATTER_MAP)
        self.assertEqual(set(ADAPTER_INVENTORY), configured_selectors)

    def test_command_fallback_order_matches_inventory(self):
        for selector, inventory in ADAPTER_INVENTORY.items():
            with self.subTest(selector=selector, operation="lint"):
                commands = LINTER_MAP.get(selector, [])
                self.assertEqual(self.command_names(commands), inventory.linters)
            with self.subTest(selector=selector, operation="format"):
                commands = FORMATTER_MAP.get(selector, [])
                self.assertEqual(self.command_names(commands), inventory.formatters)

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.execute_batched_command", return_value=0)
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli._mdformat_on_path_has_plugins", return_value=True)
    @patch("taidy.cli.is_command_available", return_value=True)
    def test_every_selector_dispatches_to_its_first_candidate(
        self, mock_available, mock_plugins, mock_exists, mock_isdir, mock_execute
    ):
        del mock_available, mock_plugins, mock_exists, mock_isdir
        for selector, inventory in ADAPTER_INVENTORY.items():
            file_path = SELECTOR_PATHS.get(selector, f"fixture{selector}")
            mode = Mode.LINT if inventory.linters else Mode.FORMAT
            expected_command = (inventory.linters or inventory.formatters)[0]

            with self.subTest(selector=selector, mode=mode):
                mock_execute.reset_mock()
                with patch(
                    "taidy.cli._ensure_prettier_pug_install",
                    return_value=(Path("/tmp/prettier.cjs"), Path("/tmp/plugin-pug.js")),
                ):
                    result = process_files([file_path], mode)

                self.assertEqual(result.exit_code, 0)
                self.assertEqual(result.tools_used, [expected_command])
                self.assertTrue(mock_execute.called)

    @patch("taidy.cli.get_platform_info", return_value={"system": "unknown"})
    @patch("taidy.cli.is_command_available", return_value=False)
    def test_suggestions_derive_from_manifest(self, mock_available, mock_platform):
        del mock_available, mock_platform

        suggestions = get_tool_suggestions({".py"})

        self.assertEqual(
            [suggestion.split(":", 1)[0] for suggestion in suggestions[".py"]],
            list(ADAPTER_MANIFEST[".py"].suggestion_tools),
        )

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command", return_value=0)
    def test_prettier_prefers_path_then_uses_bunx(self, mock_execute, mock_exists, mock_isdir):
        del mock_exists, mock_isdir
        with patch(
            "taidy.cli.is_command_available",
            side_effect=lambda command: command in {"prettier", "bunx"},
        ):
            result = process_files(["example.yml"], Mode.FORMAT)
        self.assertEqual(result.tools_used, ["prettier"])
        self.assertEqual(mock_execute.call_args.args[0][0], "prettier")

        mock_execute.reset_mock()
        with patch("taidy.cli.is_command_available", side_effect=lambda command: command == "bunx"):
            result = process_files(["example.yml"], Mode.FORMAT)
        self.assertEqual(result.tools_used, ["bunx"])
        self.assertEqual(
            mock_execute.call_args.args[0],
            (
                "bunx",
                tuple(
                    ["prettier", "--write", "--log-level", "error"]
                    + cli.prettier_editorconfig_args(cli.find_git_root(Path.cwd()))
                    + prettier_ignore_args(Path.cwd())
                ),
            ),
        )

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command", return_value=0)
    def test_markdown_prefers_mdformat_then_uvx(self, execute, exists, isdir):
        del exists, isdir
        for mode in (Mode.LINT, Mode.FORMAT):
            args = (["--check"] if mode == Mode.LINT else []) + ["--number"]
            for plugins, available, tool, prefix in (
                (True, {"mdformat", "uvx"}, "mdformat", []),
                (
                    False,
                    {"mdformat", "uvx"},
                    "uvx",
                    ["--with", "mdformat-gfm", "--with", "mdformat-frontmatter", "mdformat"],
                ),
            ):
                with self.subTest(mode=mode, tool=tool), patch(
                    "taidy.cli._mdformat_on_path_has_plugins", return_value=plugins
                ), patch(
                    "taidy.cli.is_command_available",
                    side_effect=lambda cmd, available=available: cmd in available,
                ):
                    result = process_files(["doc.md"], mode)
                self.assertEqual(result.tools_used, [tool])
                self.assertEqual(execute.call_args.args[0], (tool, tuple(prefix + args)))
            with patch("taidy.cli._mdformat_on_path_has_plugins", return_value=False), patch(
                "taidy.cli.is_command_available", side_effect=lambda cmd: cmd == "prettier"
            ):
                result = process_files(["doc.md"], mode)
            self.assertFalse(result.tools_used)
            self.assertTrue(result.unavailable)

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command", return_value=0)
    def test_python_prefers_path_then_uses_uvx(self, mock_execute, mock_exists, mock_isdir):
        del mock_exists, mock_isdir
        with patch(
            "taidy.cli.is_command_available",
            side_effect=lambda command: command in {"ruff", "uvx"},
        ):
            result = process_files(["app.py"], Mode.LINT)
        self.assertEqual(result.tools_used, ["ruff"])

        with patch(
            "taidy.cli.is_command_available",
            side_effect=lambda command: command in {"black", "uvx"},
        ):
            result = process_files(["app.py"], Mode.LINT)
        self.assertEqual(result.tools_used, ["black"])

        with patch(
            "taidy.cli.is_command_available",
            side_effect=lambda command: command in {"python", "uvx"},
        ):
            result = process_files(["app.py"], Mode.LINT)
        self.assertEqual(result.tools_used, ["python"])

        mock_execute.reset_mock()
        with patch("taidy.cli.is_command_available", side_effect=lambda command: command == "uvx"):
            result = process_files(["app.py"], Mode.LINT)
        self.assertEqual(result.tools_used, ["uvx"])
        self.assertEqual(mock_execute.call_args.args[0], ("uvx", ("ruff", "check", "--quiet")))

        with patch(
            "taidy.cli.is_command_available",
            side_effect=lambda command: command in {"black", "uvx"},
        ):
            result = process_files(["app.py"], Mode.FORMAT)
        self.assertEqual(result.tools_used, ["black"])

    @patch("taidy.cli.Path.read_bytes", new=lambda _: b"")
    @patch("taidy.cli.os.path.isdir", return_value=False)
    @patch("taidy.cli.os.path.exists", return_value=True)
    @patch("taidy.cli.execute_batched_command", return_value=0)
    def test_toml_prefers_path_then_uses_uvx(self, mock_execute, mock_exists, mock_isdir):
        del mock_exists, mock_isdir
        for mode, action in ((Mode.LINT, "lint"), (Mode.FORMAT, "format")):
            with self.subTest(mode=mode):
                with patch(
                    "taidy.cli.is_command_available", side_effect=lambda c: c in {"tombi", "uvx"}
                ):
                    result = process_files(["config.toml"], mode)
                self.assertEqual(result.tools_used, ["tombi"])
                self.assertEqual(mock_execute.call_args.args[0], ("tombi", (action,)))
                with patch("taidy.cli.is_command_available", side_effect=lambda c: c == "uvx"):
                    result = process_files(["config.toml"], mode)
                self.assertEqual(result.tools_used, ["uvx"])
                self.assertEqual(mock_execute.call_args.args[0], ("uvx", ("tombi", action)))

    def test_manifest_covers_command_maps_and_drives_adapter_policy(self):
        valid_docker_statuses = {"supported", "conditional", "unavailable"}
        valid_support_levels = {"curated", "compatibility"}
        valid_setup_statuses = {"suggestion-only", "not-suggested"}

        self.assertEqual(set(ADAPTER_MANIFEST), set(ADAPTER_INVENTORY))
        self.assertEqual(set(ADAPTER_CATALOGUE), set(ADAPTER_MANIFEST))
        self.assertIn(("ruff", "PATH"), ADAPTER_CATALOGUE[".py"].candidates)
        self.assertIn(("ruff", "uvx"), ADAPTER_CATALOGUE[".py"].candidates)
        self.assertIn(("prettier", "PATH"), ADAPTER_CATALOGUE[".yml"].candidates)
        self.assertIn(("prettier", "bunx"), ADAPTER_CATALOGUE[".yml"].candidates)
        for selector, inventory in ADAPTER_INVENTORY.items():
            adapter = ADAPTER_CATALOGUE[selector]
            manifest = ADAPTER_MANIFEST[selector]
            with self.subTest(selector=selector):
                self.assertEqual(tuple(LINTER_MAP.get(selector, [])), adapter.linters)
                self.assertEqual(tuple(FORMATTER_MAP.get(selector, [])), adapter.formatters)
                self.assertEqual(adapter.suggestion_tools, manifest.suggestion_tools)
                self.assertEqual(adapter.docker_status, manifest.docker_status)
                self.assertEqual(adapter.docker_status, inventory.docker_status)
                self.assertEqual(adapter.setup_status, inventory.setup_status)
                self.assertIn(adapter.docker_status, valid_docker_statuses)
                self.assertIn(adapter.support_level, valid_support_levels)
                self.assertIn(adapter.setup_status, valid_setup_statuses)
                self.assertEqual(
                    adapter.candidates,
                    tuple(
                        dict.fromkeys(
                            (
                                command.candidate_tool
                                or (args[0] if runner != "PATH" else command_name),
                                runner,
                            )
                            for commands in (adapter.linters, adapter.formatters)
                            for command in commands
                            for command_name, args in [command.command([])]
                            for runner in [command.runner]
                        )
                    ),
                )
                self.assertTrue(adapter.candidates)
                self.assertEqual(adapter.candidates[0][1], "PATH")
                self.assertTrue(
                    all(runner in {"PATH", "uvx", "bunx"} for _, runner in adapter.candidates)
                )

    def test_github_workflow_lint_runs_plain_actionlint(self):
        """actionlint has no `-quiet` flag, so it must receive only the files."""
        first_candidate = LINTER_MAP[".github-workflow"][0]
        for files in (
            [".github/workflows/ci.yml"],
            [".github/workflows/ci.yml", ".github/workflows/release build.yaml"],
        ):
            with self.subTest(files=files):
                self.assertEqual(first_candidate.command(files), ("actionlint", files))


if __name__ == "__main__":
    unittest.main()
