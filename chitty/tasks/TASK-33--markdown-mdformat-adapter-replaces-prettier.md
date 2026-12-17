---
title: "Markdown: mdformat adapter replaces Prettier"
status: done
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

Earlier work already implements all of this. Start by cherry-picking, oldest first: `770669c` (adapter, tests, docs), `bf7520c` (formats `PROJECT.md`) and `e274bd2` (formats `CHANGELOG.md`). On 2026-12-17 they applied cleanly to `main`. Its property test only tests reversed plugin order; extend it to any order, as criterion 1 asks. Do not reuse `df30e9f`: it changed the Chitty-managed block in `AGENTS.md`.

Then run `make format` and commit its output as a separate formatting commit. On 2026-12-17 this changed five Chitty task files (layout only) and left `AGENTS.md` untouched. The maintainer decided on 2026-12-05 that Taidy formats `chitty/` task files like any other file, so committing these formatter changes is in scope. Do not change `AGENTS.md`: only `chitty init` on the main checkout may change its managed block, and the current block already passes mdformat. If `make format` would change `AGENTS.md`, put the ticket back to `to-plan` with the diff.

Out of scope: Docker; changes to `AGENTS.md`; other Prettier file types; a hint when `mdformat` is on `PATH` without plugins.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/unit/test_adapter_inventory.py::TestAdapterInventory::test_mdformat_has_plugins`: for any version number, any order of plugin entries, `-` or `_` separators, and extra plugins with similar names (such as `mdformat-gfm-alerts` or `mdformat_frontmatter2`), `mdformat_has_plugins` is true exactly when both `mdformat-gfm` and `mdformat-frontmatter` are listed. Stub the function first so the test fails, not the import.
- [x] New test `tests/unit/test_adapter_inventory.py::TestAdapterInventory::test_markdown_prefers_mdformat_then_uvx`, patching `is_command_available` and `_mdformat_on_path_has_plugins`, shows: with plugins on `PATH`, `.md` lint and format run `mdformat` with `--number` (lint adds `--check`); otherwise they run `uvx --with mdformat-gfm --with mdformat-frontmatter mdformat` with `tools_used == ["uvx"]`; with only `prettier` available, `.md` is unavailable. The `.md` entry in `ADAPTER_INVENTORY` names no Prettier. Regression tests: the rest of `tests/unit/test_adapter_inventory.py` and `tests/unit/test_vanishing_files.py`.
- [x] `make check` passes on the ticket branch, and `git diff main -- AGENTS.md` is empty.

## Plan

Cherry-pick the specified implementation and formatting commits, extend the plugin property test to arbitrary ordering and verify it against a stub, then format, run checks, and hand off for review.

## Notes

### 2026-12-17T21:40:10Z friendly-coral-stoat

The plugin property test failed with a temporary always-false stub and passed after restoring the implementation.

### 2026-12-17T21:40:34Z friendly-coral-stoat

The newer code-span warning test mocked tool availability but not the new plugin probe, causing make check to fail with FileNotFoundError; patched the probe in that test.

### 2026-12-17T21:44:44Z daring-jade-heron

Reviewed: Markdown adapter and complete branch diff verified.
1: pass - make check passes the property test; independently replacing mdformat_has_plugins with an always-false stub in memory made it fail with False != True for both plugins present.
2: pass - make check passes adapter inventory and vanishing-file regressions; independently restoring the original Prettier maps in memory made test_markdown_prefers_mdformat_then_uvx fail with [] != ['mdformat'].
3: pass - make check exited 0; git diff main -- AGENTS.md is empty.

## Summary

Markdown uses mdformat with GFM and frontmatter plugins, preferring PATH and falling back to uvx. Plugin ordering property test fails against a stub and passes against the implementation; make check passes and AGENTS.md is unchanged.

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
- 2026-12-04T23:08:53Z honest-amber-kestrel todo → doing
- 2026-12-04T23:09:42Z honest-amber-kestrel: wrote the plan
- 2026-12-04T23:09:58Z honest-amber-kestrel: changed notes
- 2026-12-04T23:13:11Z honest-amber-kestrel: changed notes
- 2026-12-04T23:13:18Z honest-amber-kestrel: changed owner, notes
- 2026-12-04T23:13:18Z honest-amber-kestrel doing → to-plan
- 2026-12-05T10:20:08Z sunny-ginger-crane: changed dependencies, notes
- 2026-12-05T10:20:08Z sunny-ginger-crane to-plan → todo
- 2026-12-05T10:55:06Z intrepid-yellow-raven: changed notes, summary
- 2026-12-05T10:55:06Z intrepid-yellow-raven todo → blocked
- 2026-12-12T18:46:15Z able-jade-dormouse: changed notes
- 2026-12-12T18:46:17Z able-jade-dormouse blocked → todo
- 2026-12-17T18:43:20Z youthful-ginger-wren: ran work with agent_command
- 2026-12-17T18:44:13Z youthful-ginger-wren: changed owner, summary
- 2026-12-17T18:44:13Z youthful-ginger-wren todo → review
- 2026-12-17T18:45:19Z vivid-teal-badger: changed notes
- 2026-12-17T18:45:19Z vivid-teal-badger review → doing
- 2026-12-17T18:46:26Z jolly-russet-crane: ran work with agent_command
- 2026-12-17T18:47:00Z jolly-russet-crane: changed owner, notes
- 2026-12-17T18:47:00Z jolly-russet-crane doing → to-plan
- 2026-12-17T18:47:05Z jolly-russet-crane: changed notes
- 2026-12-17T20:44:08Z plan-loop: changed owner
- 2026-12-17T20:44:08Z plan-loop to-plan → planning
- 2026-12-17T20:46:06Z plan-loop: replaced notes; changed dependencies, description, acceptance criteria
- 2026-12-17T20:46:11Z plan-loop: wrote the plan
- 2026-12-17T20:46:13Z plan-loop planning → cold-read
- 2026-12-17T20:46:43Z plan-loop: cold read
- 2026-12-17T20:46:44Z plan-loop cold-read → planning
- 2026-12-17T20:46:49Z plan-loop: changed description
- 2026-12-17T20:46:49Z plan-loop planning → to-approve
- 2026-12-17T20:47:17Z plan-loop: changed owner
- 2026-12-17T21:19:11Z human to-approve → todo
- 2026-12-17T21:39:12Z friendly-coral-stoat todo → doing
- 2026-12-17T21:39:32Z friendly-coral-stoat: ran work with agent_command
- 2026-12-17T21:39:49Z friendly-coral-stoat: wrote the plan
- 2026-12-17T21:40:10Z friendly-coral-stoat: changed notes
- 2026-12-17T21:40:34Z friendly-coral-stoat: changed notes
- 2026-12-17T21:40:48Z friendly-coral-stoat: changed summary
- 2026-12-17T21:40:54Z friendly-coral-stoat: changed owner
- 2026-12-17T21:40:54Z friendly-coral-stoat doing → review
- 2026-12-17T21:43:04Z daring-jade-heron: ran review with agent_command
- 2026-12-17T21:44:44Z daring-jade-heron: changed notes; ticked acceptance criteria
- 2026-12-17T21:44:44Z daring-jade-heron review → done
