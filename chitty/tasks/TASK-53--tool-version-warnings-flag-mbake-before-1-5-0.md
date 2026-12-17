---
title: "Tool version warnings: flag mbake before 1.5.0"
status: done
labels:
  - formatting
priority: high
created: 2026-12-17
moved_from: TASK-VQ8MZ8
---

## Description

Taidy runs whatever `mbake` is on `PATH` to format Makefiles. `mbake` before 1.5.0 turns off `ensure_final_newline` by default, so `taidy format` strips the final newline from every Makefile: Git shows `\ No newline at end of file` and unrelated diffs pick up noise. `mbake` 1.5.0 fixed the default. Users with an old install get no hint about the cause.

Taidy should warn when it is about to run a tool whose installed version is known to misbehave, naming the tool, the installed version, the problem, and the version to upgrade to. It still runs the tool.

Contract:

- Taidy holds one list of known-bad tool versions: tool name, first good version, and a one-line reason. It starts with one entry, `mbake` before 1.5.0, reason: strips the final newline from Makefiles.
- The check runs only when taidy will actually run a listed tool (not in `--dry-run`), once per tool per run, even when formatting reruns the tool until files are stable. Unlisted tools are never asked for their version.
- Taidy asks the tool for its version with `<tool> --version`. The installed version is the first dotted number of two or three integers (`1.5`, `1.4.6`) in the output; anything after it, such as `mbake`'s update notice `New version available: v1.5.0`, is ignored. Missing parts count as zero, so `1.5` equals `1.5.0`.
- The warning is a `logger.warning`, like taidy's other warnings. If the version command fails or its output holds no version number, taidy warns that it could not check that tool's version, and carries on.
- Deciding the warning from a tool name and its version output is a pure function that tests can call directly.

Out of scope: refusing to run a bad version, installing or upgrading tools, and prerelease or suffixed versions.

Split from `TASK-50` (Rust edition). Reported from make-mate.

## Acceptance Criteria

- [x] A Hypothesis property test, `tests/unit/test_tool_versions.py` class `TestToolVersionWarnings`, varies the version, digit-free text before it, and any text after it that starts with whitespace, and shows that the pure function returns a warning naming the installed version, `1.5.0` and the problem for every `mbake` version below 1.5.0, and no warning for 1.5.0 and above (including `1.5`). An example test in the same class shows output with no version number gives the could-not-check warning.
- [x] A test in `tests/unit/test_tool_versions.py` class `TestToolVersionCheckInRun` shows that formatting a Makefile with `mbake` 1.4.6, where the first format pass changes the file so `mbake` runs again, calls `mbake --version` once, logs one warning naming `mbake`, `1.4.6`, `1.5.0` and the final-newline problem, and still runs `mbake`.
- [x] Tests in the same class show that a failing `mbake --version` logs the could-not-check warning and still runs `mbake`, and that `--dry-run` on a Makefile, and formatting a Python file with an available `ruff` that does run, never ask any tool for its version.

## Plan

Add a pure version-warning policy and check listed tools immediately before their first executed batch, sharing per-run state across phases and stabilization passes. Add property and execution tests, verify regression before implementation, then format and run project checks.

## Notes

### 2026-12-17T21:48:42Z plucky-bronze-yellowhammer

Regression evidence: .venv/bin/python -m unittest tests.unit.test_tool_versions fails before implementation: missing pure function and no version call or warning; dry-run and unlisted-tool tests pass.

### 2026-12-17T21:49:36Z plucky-bronze-yellowhammer

The review check reformatted the newly tracked test import; committed that mechanical change after inspecting the diff.

### 2026-12-17T21:52:10Z quick-maroon-heron

Reviewed: Complete diff inspected; make check and the focused version tests pass.
1: pass - .venv/bin/python -m unittest tests.unit.test_tool_versions exercises the property and missing version; on the merge base with the new tests applied both errored because tool_version_warning did not exist.
2: pass - the focused suite verifies two formatter runs, one version call and one warning; on the merge base test_old_version_checked_once_across_passes failed with 0 != 1 version calls.
3: pass - the focused suite verifies failed checks continue formatting, dry runs make no calls and ruff runs without a version call; on the merge base the failed-check test failed with no warning, while the dry-run and unlisted-tool safeguards already passed.

## Summary

Added per-run warnings for known bad tool versions, starting with mbake before 1.5.0; formatting continues if the check fails. Property and orchestration tests cover parsing, retries, dry runs, and unlisted tools. make test and make typecheck pass; regression tests failed before the fix.

## History

- 2026-12-17T18:46:09Z intrepid-amber-dormouse → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-VQ8MZ8
- 2026-12-17T20:44:39Z intrepid-amber-dormouse: changed priority, notes
- 2026-12-17T20:48:26Z plan-loop: changed owner
- 2026-12-17T20:48:26Z plan-loop to-plan → planning
- 2026-12-17T21:20:19Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T21:20:24Z plan-loop planning → cold-read
- 2026-12-17T21:20:44Z plan-loop: cold read
- 2026-12-17T21:20:45Z plan-loop cold-read → planning
- 2026-12-17T21:20:59Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:21:01Z plan-loop planning → cold-read
- 2026-12-17T21:21:25Z plan-loop: cold read
- 2026-12-17T21:21:28Z plan-loop cold-read → planning
- 2026-12-17T21:21:48Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:21:53Z plan-loop planning → cold-read
- 2026-12-17T21:22:22Z plan-loop: cold read
- 2026-12-17T21:22:23Z plan-loop cold-read → planning
- 2026-12-17T21:22:32Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:22:33Z plan-loop planning → cold-read
- 2026-12-17T21:22:57Z plan-loop: cold read
- 2026-12-17T21:22:58Z plan-loop cold-read → planning
- 2026-12-17T21:23:05Z plan-loop: changed acceptance criteria
- 2026-12-17T21:23:07Z plan-loop planning → cold-read
- 2026-12-17T21:23:28Z plan-loop: cold read
- 2026-12-17T21:23:31Z plan-loop cold-read → planning
- 2026-12-17T21:23:42Z plan-loop: changed acceptance criteria
- 2026-12-17T21:23:42Z plan-loop planning → to-approve
- 2026-12-17T21:24:12Z plan-loop: changed owner
- 2026-12-17T21:45:45Z human to-approve → todo
- 2026-12-17T21:47:06Z plucky-bronze-yellowhammer todo → doing
- 2026-12-17T21:48:02Z plucky-bronze-yellowhammer: ran work with agent_command
- 2026-12-17T21:48:18Z plucky-bronze-yellowhammer: wrote the plan
- 2026-12-17T21:48:42Z plucky-bronze-yellowhammer: changed notes
- 2026-12-17T21:49:36Z plucky-bronze-yellowhammer: changed notes
- 2026-12-17T21:49:49Z plucky-bronze-yellowhammer: changed owner, summary
- 2026-12-17T21:49:49Z plucky-bronze-yellowhammer doing → review
- 2026-12-17T21:51:12Z quick-maroon-heron: ran review with agent_command
- 2026-12-17T21:52:10Z quick-maroon-heron: changed notes; ticked acceptance criteria
- 2026-12-17T21:52:10Z quick-maroon-heron review → done
