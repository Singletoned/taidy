---
title: "Markdown: mdformat adapter replaces Prettier"
status: todo
labels:
  - formatting
created: 2026-12-04
moved_from: TASK-EC5QWZ
---

## Description

Prettier changes what Markdown means. On 2026-12-04, `taidy format` over the 808 ticket files in the chitty repository changed the rendered HTML of 12 files (checked with markdown-it-py). mdformat refuses any change that would alter the rendered HTML; `mdformat --number` over the same files changed none.

Change the `.md` adapter in `taidy/cli.py` to mdformat only, with no Prettier fallback (decided 2026-12-04). The Docker image and Docker tests follow in a separate ticket that depends on this one.

- Lint: `mdformat --check --number <files>`. Format: `mdformat --number <files>`. Without `--number`, mdformat renumbers ordered lists as `1.`.
- Required plugins: `mdformat-gfm` (includes tables) and `mdformat-frontmatter`. Not `mdformat-tables`, which pins mdformat below 1.0.
- Candidate 1, PATH: available when `mdformat` is on `PATH` and its `--version` output lists both plugins, for example `mdformat 1.0.0 (mdformat-gfm 1.0.0, mdformat_frontmatter 2.2.0)`. Add a pure function `mdformat_has_plugins(version_output: str) -> bool`, matching whole plugin names with `-` or `_`. Add `_mdformat_on_path_has_plugins()`, cached with `functools.lru_cache`: it checks `is_command_available("mdformat")`, then runs `mdformat --version` with `check=True` (a failure raises) and passes stdout to `mdformat_has_plugins`.
- Candidate 2: `uvx --with mdformat-gfm --with mdformat-frontmatter mdformat ...`, gated on `is_command_available("uvx")`, with `runner="uvx"` and `candidate_tool="mdformat"` (otherwise `_candidate_declarations` reads `--with` as the package).
- Neither available: `.md` is unavailable, as for other missing tools.
- Manifest: `(".md", ("mdformat",), "supported", "curated")`. In `get_tool_suggestions` install data, suggest `uv tool install mdformat --with mdformat-gfm --with mdformat-frontmatter`.

In `tests/unit/test_adapter_inventory.py`, change the `ADAPTER_INVENTORY` `.md` entry to `(("mdformat", "uvx"), ("mdformat", "uvx"), "supported", "suggestion-only")`. Update tests that use `.md` as a Prettier example to use `.yml` instead: in `tests/unit/test_adapter_inventory.py`, `test_prettier_checks_report_warnings` (including its `found` set), `test_prettier_ignore_paths`, `test_prettier_prefers_path_then_uses_bunx` and the `.md` assertions in `test_manifest_covers_command_maps_and_drives_adapter_policy`; and the `.md` files in `tests/unit/test_vanishing_files.py`, whose `--write` lint/format split and `prettier failed` message assume Prettier. Patch `_mdformat_on_path_has_plugins` in unit tests rather than running real mdformat (to `True` in `test_vanishing_files.py`). Update `README.md`, help text near lines 51 and 74 of `taidy/cli.py`, and `CHANGELOG.md`.

Expect `make format` to rewrite many Markdown files here; commit that separately.

Out of scope: Docker; other Prettier file types; a hint when `mdformat` is on `PATH` without plugins.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/unit/test_adapter_inventory.py::TestAdapterInventory::test_mdformat_has_plugins`: for any version number, any order of plugin entries, `-` or `_` separators, and extra plugins with similar names (such as `mdformat-gfm-alerts` or `mdformat_frontmatter2`), `mdformat_has_plugins` is true exactly when both `mdformat-gfm` and `mdformat-frontmatter` are listed. Stub the function first so the test fails, not the import.
- [ ] New test `tests/unit/test_adapter_inventory.py::TestAdapterInventory::test_markdown_prefers_mdformat_then_uvx`, patching `is_command_available` and `_mdformat_on_path_has_plugins`, shows: with plugins on `PATH`, `.md` lint and format run `mdformat` with `--number` (lint adds `--check`); otherwise they run `uvx --with mdformat-gfm --with mdformat-frontmatter mdformat` with `tools_used == ["uvx"]`; with only `prettier` available, `.md` is unavailable. The `.md` entry in `ADAPTER_INVENTORY` names no Prettier. Regression tests: the rest of `tests/unit/test_adapter_inventory.py` and `tests/unit/test_vanishing_files.py`.

## History

- 2026-12-04T22:37:10Z jolly-zinc-zander → backlog
- 2026-12-04T22:37:10Z jolly-zinc-zander: changed notes
- 2026-12-04T22:55:25Z jolly-zinc-zander: replaced notes; changed title, labels, description
- 2026-12-04T22:55:25Z jolly-zinc-zander backlog → planning
- 2026-12-04T22:55:26Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:55:27Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:55:28Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:55:29Z jolly-zinc-zander planning → cold-read
- 2026-12-04T22:55:36Z jolly-zinc-zander: changed description, acceptance criteria
- 2026-12-04T22:57:00Z jolly-zinc-zander: changed title, description, acceptance criteria
- 2026-12-04T22:57:00Z jolly-zinc-zander cold-read → planning
- 2026-12-04T22:57:00Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:57:01Z jolly-zinc-zander planning → cold-read
- 2026-12-04T22:58:13Z jolly-zinc-zander: changed description
- 2026-12-04T22:58:13Z jolly-zinc-zander cold-read → planning
- 2026-12-04T22:58:15Z jolly-zinc-zander planning → todo
- 2026-12-04T22:58:24Z jolly-zinc-zander: renumbered from TASK-EC5QWZ
