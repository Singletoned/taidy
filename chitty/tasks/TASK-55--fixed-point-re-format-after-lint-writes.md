---
title: "Fixed point: re-format after lint writes"
status: todo
labels:
  - formatting
priority: high
created: 2026-12-17
moved_from: TASK-ZQF3W9
---

## Description

One `taidy` run (format then lint) must leave the files it was given at a fixed point: running `taidy` again on the same files changes none of them. This covers successful runs and tools whose changes are file-local. Files that tools write outside their batches (such as `just --fmt` on the current directory), and a lint fix to one file that changes how another formats (such as a config file), are not covered.

It does not when a linter rewrites files: circuitry's `pyproject.toml` sets `[tool.ruff] fix = true` and `unsafe-fixes = true`, so the lint phase's `ruff check` applies fixes after the format loop (`_execute_format_phase` in `taidy/cli.py`) has finished. Reproduced on 2026-12-17 with ruff 0.16.1 and this `pyproject.toml`:

```toml
[tool.ruff]
fix = true
unsafe-fixes = true
line-length = 60
[tool.ruff.lint]
extend-select = ["C4"]
```

and `a.py` containing `x = dict(alpha=1, beta=2, gamma=3, delta=4, epsilon=5)`. After `taidy a.py`, the file holds a one-line dict literal and `ruff format --check a.py` fails.

Decision: keep honouring the project's linter config (no `--no-fix`). When a lint pass changes files, run the format phase (with its existing inner loop) on only the files that lint changed, then run the whole lint phase again. Allow at most `MAX_FORMAT_PASSES` lint passes. The run succeeds when a lint pass changes nothing, because the format phase before it already ended with no changes. If the lint pass numbered `MAX_FORMAT_PASSES` still changes files, fail with exit code 1 and an error naming those files, like the existing "did not stabilise" error. If a re-format fails or does not stabilise, the run stops and returns that failure, as a format failure does today. Otherwise the run's lint result (exit code and errors) is the last lint pass's result. Tool output from earlier passes is still printed as it happens.

The real-tool test needs the pinned ruff in the normal test environment: move `ruff==0.16.1` from the `dev` optional extra into the `dev` dependency group (which `uv sync` and `uv run` install by default), and update `uv.lock`. Drop the `dev` extra; nothing outside this repo installs it.

In scope: runs that do both phases (the default). Out of scope: lint-only runs (`taidy lint`), and changing which tools run or their flags.

## Acceptance Criteria

- [ ] A new Hypothesis property test in `tests/unit/test_linter_execution.py` `TestProcessFilesOrchestration`, with mocked tools and two files, varies how many lint passes rewrite one file and whether each lint pass exits nonzero. When the lint passes that rewrite it are fewer than `MAX_FORMAT_PASSES`, only that file is formatted again after each rewrite, lint runs again on both files, and the result is the last lint pass's. When every one of the `MAX_FORMAT_PASSES` lint passes rewrites it, the result is exit code 1 with an error naming that file.
- [ ] A new integration test in `tests/integration/test_file_system_operations.py` runs the real pinned `ruff` on the example above in a temporary project. It shows one `taidy` run leaves `ruff format --check` passing, and a second run changes nothing.
- [ ] Regression tests: `TestProcessFilesOrchestration.test_formatting_retries_changed_files_until_stable` and `test_formatting_fails_when_files_do_not_stabilize` pass.
- [ ] A new test in `TestProcessFilesOrchestration` shows that when the re-format after a lint rewrite fails, and separately when it does not stabilise, `process_files` returns that failure and runs no further lint pass.

## Notes

### 2026-12-17T18:44:46Z intrepid-amber-dormouse

Suggestion origin: circuitry

## History

- 2026-12-17T18:44:45Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:46Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:51Z intrepid-amber-dormouse: changed labels, priority
- 2026-12-17T18:45:51Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-ZQF3W9
- 2026-12-17T18:48:52Z intrepid-amber-dormouse to-plan → planning
- 2026-12-17T18:50:07Z intrepid-amber-dormouse: changed title, description, acceptance criteria
- 2026-12-17T18:50:12Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:52:02Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:52:03Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:52:24Z intrepid-amber-dormouse: changed description, acceptance criteria
- 2026-12-17T18:52:30Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:52:55Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:52:55Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:53:14Z intrepid-amber-dormouse: changed description
- 2026-12-17T18:53:15Z intrepid-amber-dormouse: changed acceptance criteria
- 2026-12-17T18:53:21Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:53:44Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:53:45Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:53:55Z intrepid-amber-dormouse: changed description
- 2026-12-17T18:53:56Z intrepid-amber-dormouse: changed acceptance criteria
- 2026-12-17T18:53:57Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:54:40Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:54:40Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:54:47Z intrepid-amber-dormouse: changed description
- 2026-12-17T18:54:48Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:55:15Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:55:16Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:55:22Z intrepid-amber-dormouse: changed description, acceptance criteria
- 2026-12-17T18:55:23Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:55:50Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:55:50Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:55:54Z intrepid-amber-dormouse planning → todo
