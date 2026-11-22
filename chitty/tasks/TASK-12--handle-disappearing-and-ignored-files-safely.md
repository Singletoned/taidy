---
title: Handle disappearing and ignored files safely
status: backlog
labels:
  - reliability
priority: high
created: 2026-11-13
---

## Description

Make file collection and formatting robust when files disappear during a run, and avoid collecting files ignored by Git when `taidy` operates on a repository tree. A file deleted or replaced between collection and the post-format comparison must not crash the run; it should be skipped with an actionable diagnostic if the result cannot be determined. Git-ignored files must not enter the formatting or linting batches when Git metadata is available. Preserve current behavior for non-Git directories and explicitly selected files unless the existing contract says otherwise.

Property testing: the repository currently has no property-testing tool; add Hypothesis to the development test dependencies if needed. Extract pure planning/comparison helpers and generate arbitrary collections of paths with states such as present, deleted, changed, ignored, tracked, and untracked. Assert invariants: ignored paths never enter repository-tree batches; deletion never produces an exception; unchanged files are not reported as changed; changed files are reported at most once; and filtering is idempotent. Use focused filesystem integration tests only for the OS and Git boundary.

Out of scope: synchronizing with generators or locking files against concurrent writers, changing explicit-file selection semantics without a documented decision, and broad refactoring of repository discovery.

## Acceptance Criteria

- [ ] Property tests prove generated file-state collections preserve the invariants that ignored paths are excluded, deleted paths cannot crash comparison, unchanged paths are omitted, and changed paths are reported at most once.
- [ ] Integration coverage reproduces a file disappearing after formatting and proves `taidy` completes with an actionable diagnostic rather than a `FileNotFoundError`.
- [ ] Repository-tree integration coverage proves Git-ignored generated files are excluded while tracked and eligible untracked files remain selectable, and non-Git fallback behavior is covered.
- [ ] `discover_files_in_directory` omits every file under a directory that Git reports as a single `!! dir/` line, and a Git failure in `get_git_ignored_files` (no `git`, or exit 128 for dubious ownership as in the Docker image over a host mount) is reported, not silently treated as no ignored files.

## Notes

The suggested implementation must first run the new regression tests against the current implementation and record that they fail.

Found while planning `TASK-15`: `get_git_ignored_files` (`taidy/cli.py:590`) parses `git status --ignored --porcelain=v1`, which reports a wholly ignored directory as one `!! ignored/` line, so `discover_files_in_directory` still returns `ignored/x.py`. It also swallows `OSError` (for example no `git` on `PATH`) at debug level, so ignore rules silently stop applying. `TASK-15` depends on this.

Merged from `TASK-26` (circuitry suggestion, 2026-10-31): `mate format` ran while `mate dev` regenerated gitignored `output/`; `_changed_format_batches` raised `FileNotFoundError: output/2026-11.html` from `Path(file).read_bytes()` (then `cli.py:1358`). Respecting `.gitignore` for whole directories would have avoided it.

## History

- 2026-11-13T17:50:39Z tidy-navy-dormouse → backlog
- 2026-11-22T10:01:28Z jolly-maroon-jay: changed notes
- 2026-11-22T10:03:38Z jolly-maroon-jay: changed acceptance criteria
- 2026-11-22T11:05:54Z jolly-maroon-jay: changed notes
