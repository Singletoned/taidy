---
title: "Markdown: mdformat adapter replaces Prettier"
status: planning
labels:
  - formatting
  - owner:plan-loop
depends_on:
  - TASK-36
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

## Plan

Characterize plugin detection and Markdown dispatch with failing tests, then implement the mdformat PATH/uvx candidates, update existing tests and documentation, run formatting and checks, and commit repository-wide Markdown formatting separately.

## Notes

### 2026-12-04T23:09:58Z honest-amber-kestrel

The plugin property test failed against the required stub: both required plugins present returned false.

### 2026-12-04T23:13:11Z honest-amber-kestrel

The implementation and tests are committed, but the configured `make check` fails: mdformat requires changes to the Chitty-managed block in `AGENTS.md`, three Chitty task files, and the intentionally poorly formatted Markdown fixture. `make format` also changes `chitty.toml`. I restored those changes because ticket-branch instructions prohibit editing the managed block or config, and task files must be edited through Chitty. The fixture should remain deliberately unformatted. `make test` and `make typecheck` pass; the property test failed against the stub before the fix. Please decide how repository-wide formatting/checks should exclude managed files and fixtures without violating those constraints. An mdformat config exclusion is one option, but mdformat currently only supports config exclusions on Python 3.13+, whereas this project targets Python 3.8+. Replan the check/format policy before review.

### 2026-12-04T23:13:18Z honest-amber-kestrel

The implementation and tests are committed, but `make check` fails because mdformat requires changes to the Chitty-managed block in `AGENTS.md`, three Chitty task files, and the deliberately poorly formatted Markdown fixture. `make format` also changes prohibited `chitty.toml`; those changes were restored. Ticket-branch instructions prohibit editing the managed block or config, and task files must be edited through Chitty. `make test` and `make typecheck` pass, and the property test failed against the stub before the fix. Please decide how format and check should handle managed files and fixtures. An mdformat config exclusion is one option, but mdformat supports config exclusions only on Python 3.13+, while this project targets Python 3.8+.

### 2026-12-05T10:20:08Z sunny-ginger-crane

Decided 2026-12-05 (maintainer): Taidy formats `chitty/`, the Chitty-managed block in `AGENTS.md` and `chitty.toml` like any other file; if Chitty writes badly formatted files, the check should say so. So run `make format` and commit what it changes in those files as a separate formatting commit. Checked on main: mdformat changes only two of them, and neither change alters meaning (it joins a code span that wrapped across lines in `AGENTS.md`, and escapes backslashes in `TASK-11`). The deliberately bad `tests/sample_files/poorly_formatted.md` is excluded by `.taidyignore` from `TASK-36`, which this ticket now waits on. Rebase onto `main` after `TASK-36` lands.

### 2026-12-05T10:55:06Z intrepid-yellow-raven

Configured check fails on managed files that the current ticket-branch instructions prohibit editing; the earlier formatting decision conflicts with those instructions.

### 2026-12-12T18:46:15Z able-jade-dormouse

Unblocked (maintainer-approved, 2026-12-12): rebased onto `main` and committed `make format` output as "Format Markdown with mdformat" (`AGENTS.md` managed block plus five task files; layout only, mdformat preserves rendered HTML). `make check` now passes on this branch. Per the 2026-12-05 decision, formatting Chitty-managed files is allowed here.

### 2026-12-17T18:45:19Z vivid-teal-badger

Review failed (work): the branch changes Chitty's managed block in AGENTS.md; only chitty init on the main checkout may change it. Restore that block from main.

### 2026-12-17T18:47:00Z jolly-russet-crane

Review requests restoring the Chitty-managed block in `AGENTS.md` to `main` (the branch differs only in Markdown line wrapping), but this session's ticket-branch instructions explicitly say never to edit that block. The earlier maintainer note allowing formatting conflicts with the current instruction. `git diff main...HEAD -- AGENTS.md` shows the change; `uvx --with mdformat-gfm --with mdformat-frontmatter mdformat --check --number /tmp/taidy-task33-main-agents.md` passes on the current `main` version. Please resolve who may restore the block, or arrange that restoration outside this ticket session; then review can resume.

### 2026-12-17T18:47:05Z jolly-russet-crane

Branch removed on return to planning. Earlier work, oldest first (git cherry-pick if useful):
770669cfa4ae8e77a7786bb4484e8800e1d57620
bf7520c8e687da4407823750eaee65fbfd2e3caa
e274bd295975b20b454d5fdf5d510b185b4050ee
df30e9f0c5209f1a1c73c605b919a23fe0a3afe5

## Summary

Rebased onto the integration branch and resolved formatting and ticket history conflicts. Markdown uses mdformat with GFM and frontmatter plugins and a uvx fallback. Configured setup and make check pass.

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
