---
title: Say which files fail when a Prettier check fails
status: done
labels:
  - bug
depends_on:
  - TASK-21
created: 2026-11-22
---

## Description

Every Prettier lint (check) command passes `--log-level error`. At that level `prettier --check` prints nothing for a file that is not formatted, because Prettier reports those as warnings. So `taidy lint` exits 1 with no output, and the user cannot tell which file or tool failed. Seen 2026-11-22: `taidy lint .` in `make check` on the `task-21` worktree exited 1 silently; `prettier --check` by hand showed `[warn] chitty/tasks/TASK-21--...md`.

Change every Prettier command in `LINTER_MAP` (`taidy/cli.py`) that passes `--check` to pass `--log-level warn` instead of `--log-level error`. They are `_prettier_check`, the `.js`, `.jsx`, `.ts` and `.tsx` Prettier candidates, the Prettier candidate in `_yaml_lint` (used by `.yml` and `.yaml`), and the inline Prettier candidate in `.github-workflow`. Checked with Prettier 3.7.4: at `warn`, a clean file prints nothing and exits 0, and a file that is not formatted prints `[warn] <file>` and exits 1. Leave `--write` commands at `--log-level error`, since a successful write needs no output.

No property test: the set is fixed. The unit test iterates every candidate in `LINTER_MAP`, so a Prettier check candidate added later is covered too.

Out of scope: `--write` commands; the `.pug` command (`TASK-1` reworks it); a general message for any tool that fails without output.

## Acceptance Criteria

- [x] A unit test in `tests/unit/test_adapter_inventory.py` iterates every candidate of every selector in `LINTER_MAP`, calls `command(["a.md"])`, and for each whose tool is `prettier` and whose arguments include `--check` asserts the arguments contain `--log-level` followed by `warn` and do not contain `error`. It asserts it found at least one such candidate for `.md`, `.ts` and `.yml`. It fails on today's code.
- [x] A Docker test in `tests/docker_tests/test_markdown.py` writes `bad.md` containing `# T` and `- a` with no blank line between them into a temporary directory and runs `lint bad.md` in the `node18` environment, passing the directory as `working_directory=` (keyword; it excludes `sample_files`). It asserts a non-zero exit and that some line of stdout plus stderr starts with `[warn] bad.md` (the `INFO: Running:` log line also names the file, so matching `bad.md` alone would pass today); on a second run with `good.md`, which has the blank line, it asserts exit 0 and no `[warn]`. The `[warn] bad.md` assertion fails on today's code, and the review note quotes `make test-docker` passing.
- [x] `make test`, `make typecheck` and `make check` pass.

## Plan

Add inventory and Docker regression tests, verify failures, update Prettier check log levels, then run formatting and required checks.

## Notes

Both new regression tests failed before the fix: inventory log level mismatch and Docker missing [warn] bad.md.

Reviewed: Regression tests fail against the original implementation and pass with the fix.
1: pass - inventory test passes; with main version of taidy/cli.py it printed FAILED (failures=12), error versus warn.
2: pass - make test-docker printed Ran 32 tests and OK; with main version of taidy/cli.py the Markdown Docker suite printed AssertionError: False is not true for the warning assertion and FAILED (failures=1).
3: pass - make test, make typecheck and make check exited 0; typecheck printed Success: no issues found and check printed All checks passed.

## Summary

Prettier checks now report warning filenames; write commands remain quiet. Both regression tests failed before the fix. Verified make test, make typecheck, make check and make test-docker (32 tests passed). No follow-ups.

## History

- 2026-11-22T12:49:11Z jolly-maroon-jay → backlog
- 2026-11-22T13:26:06Z jolly-maroon-jay: changed dependencies, description, acceptance criteria
- 2026-11-22T13:26:06Z jolly-maroon-jay backlog → planning
- 2026-11-22T13:26:24Z jolly-maroon-jay planning → cold-read
- 2026-11-22T13:27:02Z jolly-maroon-jay: changed acceptance criteria
- 2026-11-22T13:27:02Z jolly-maroon-jay cold-read → planning
- 2026-11-22T13:27:03Z jolly-maroon-jay planning → cold-read
- 2026-11-22T13:27:32Z jolly-maroon-jay: changed description
- 2026-11-22T13:27:32Z jolly-maroon-jay cold-read → planning
- 2026-11-22T13:27:33Z jolly-maroon-jay planning → todo
- 2026-11-22T16:54:08Z sunny-khaki-jay todo → doing
- 2026-11-22T16:54:21Z sunny-khaki-jay: wrote the plan
- 2026-11-22T16:54:51Z sunny-khaki-jay: changed notes
- 2026-11-22T16:57:21Z sunny-khaki-jay: changed summary
- 2026-11-22T16:57:23Z sunny-khaki-jay doing → review
- 2026-11-22T17:00:40Z lively-ebony-toad: changed notes; ticked acceptance criteria
- 2026-11-22T17:00:40Z lively-ebony-toad review → done
