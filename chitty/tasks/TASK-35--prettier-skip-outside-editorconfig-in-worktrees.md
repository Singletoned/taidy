---
title: "Prettier: skip outside .editorconfig in worktrees"
status: done
labels:
  - formatting
created: 2026-12-04
moved_from: TASK-SKRR7P
---

## Description

Prettier stops looking for `.editorconfig` files at the project root, which it finds by a `.git` directory. In a Git worktree `.git` is a file, so Prettier walks past the repository and reads `~/.editorconfig`. Echonomicon saw this on 2026-11-27: `prettier --log-level debug --check <ticket>.md` loaded `{"useTabs":false,"tabWidth":4}` in a worktree and `null` in the main checkout, so YAML front-matter lists were indented 4 spaces in worktrees and 2 in main. The back-and-forth dirtied a ticket worktree and blocked a review. Chitty runs all ticket work in worktrees, so every Taidy user of Chitty is exposed.

Change: when Taidy runs Prettier inside a Git worktree whose root has no `.editorconfig`, pass `--no-editorconfig`. Otherwise pass nothing new.

- Add a pure function `prettier_editorconfig_args(root: Path | None) -> list[str]` in `taidy/cli.py`, next to `prettier_ignore_args`. It returns `["--no-editorconfig"]` only when `root / ".git"` is a file (a linked worktree or a submodule; Prettier misses both) and `root / ".editorconfig"` does not exist; `root` is `None` outside a repository.
- Call it from `_prettier_ignore_args` (rename that helper to `_prettier_args` if it reads better), so every Prettier command in `_prettier_check`, `_prettier_write` and the `bunx` candidates gets it. `find_git_root` already accepts a `.git` file. Put the new flag before the ignore arguments so `test_prettier_ignore_paths`, which checks the last 5 arguments, keeps passing. Also add the flag to the Pug command, `_pug_prettier_command`, which builds its own arguments. Update `test_prettier_prefers_path_then_uses_bunx`, which compares the exact `bunx` arguments: build its expected list with `prettier_editorconfig_args`, so it passes in a worktree as well as the main checkout.

Accepted side effect: with the flag, Prettier also ignores an `.editorconfig` in a subdirectory when the root has none. Out of scope: an `.editorconfig` in a subdirectory, or one without `root = true` (Prettier then still walks up; rare, and the repo owner controls it); replacing Prettier (a separate ticket).

Property testing: none; the input is a small fixed set of 5 cases, all listed in criterion 1.

## Acceptance Criteria

- [x] New test `tests/unit/test_adapter_inventory.py::TestAdapterInventory::test_prettier_editorconfig_args` covers `prettier_editorconfig_args` for: `None`; a `.git` directory with and without `.editorconfig`; a `.git` file with `.editorconfig` (all `[]`); and a `.git` file without `.editorconfig` (`["--no-editorconfig"]`).
- [x] New test `tests/unit/test_adapter_inventory.py::TestAdapterInventory::test_prettier_commands_skip_editorconfig_in_worktree` builds a temporary root with a `.git` file and no `.editorconfig`, changes into it, and asserts every Prettier command in `LINTER_MAP` and `FORMATTER_MAP` contains `--no-editorconfig`: the `prettier` and `bunx` candidates, and the `.pug` command (patch `_ensure_prettier_pug_install` as other tests in that file do). Regression tests: `tests/unit/test_adapter_inventory.py::TestAdapterInventory::test_prettier_ignore_paths` and `test_prettier_prefers_path_then_uses_bunx`.

## Plan

Add failing unit coverage for the five root cases and all Prettier command variants, then implement root-sensitive arguments for normal and Pug commands. Run formatting, tests and type checking, commit, and hand off for review.

## Notes

### 2026-12-04T23:26:54Z quick-teal-urchin

Before the fix, both new tests failed: the helper was absent and 42 Prettier command variants lacked the flag.

### 2026-12-04T23:28:28Z quick-teal-urchin

The review check normalized a test import during linting; committed its mechanical change before rerunning the check.

### 2026-12-04T23:30:58Z kind-pearl-quail

Reviewed: implementation and complete diff inspected; make test and make typecheck pass.
1: pass - test_prettier_editorconfig_args passes for all five cases; running it with the branch test on the merge base fails with AttributeError because the helper is absent.
2: pass - test_prettier_commands_skip_editorconfig_in_worktree and both named regression tests pass; running the new command test with the branch test on the merge base fails with 42 missing-flag assertions, including Pug.

## Summary

Prettier and Pug commands skip external editorconfig when the Git root is a file-based worktree without a root config. Added five-case and command inventory coverage; make test and make typecheck pass.

## History

- 2026-12-04T22:37:07Z jolly-zinc-zander → backlog
- 2026-12-04T22:37:08Z jolly-zinc-zander: changed notes
- 2026-12-04T22:54:26Z jolly-zinc-zander: replaced notes; changed title, labels, description
- 2026-12-04T22:54:26Z jolly-zinc-zander backlog → planning
- 2026-12-04T22:54:27Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:54:28Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:54:30Z jolly-zinc-zander planning → cold-read
- 2026-12-04T22:56:21Z jolly-zinc-zander: changed description, acceptance criteria
- 2026-12-04T22:56:21Z jolly-zinc-zander cold-read → planning
- 2026-12-04T22:56:22Z jolly-zinc-zander planning → todo
- 2026-12-04T22:58:24Z jolly-zinc-zander: renumbered from TASK-SKRR7P
- 2026-12-04T23:26:14Z quick-teal-urchin todo → doing
- 2026-12-04T23:26:27Z quick-teal-urchin: wrote the plan
- 2026-12-04T23:26:54Z quick-teal-urchin: changed notes
- 2026-12-04T23:27:48Z quick-teal-urchin: changed summary
- 2026-12-04T23:28:28Z quick-teal-urchin: changed notes
- 2026-12-04T23:29:05Z quick-teal-urchin: changed owner
- 2026-12-04T23:29:05Z quick-teal-urchin doing → review
- 2026-12-04T23:30:58Z kind-pearl-quail: changed notes; ticked acceptance criteria
- 2026-12-04T23:30:58Z kind-pearl-quail review → done
