---
title: Reject Git conflict markers during formatting and linting
status: backlog
labels:
  - reliability
priority: high
created: 2026-11-13
---

## Description

Add a deterministic conflict-marker validation phase to `taidy` that fails loudly when any processed text file contains a line beginning with `<<<<<<< `, `>>>>>>> `, or `||||||| `. Report each finding as `file:line`. Do not check `=======` lines: they are valid Markdown setext heading underlines, and the three markers above are enough to catch a leftover conflict. Keep this check independent of external formatters.

Property testing: the repository currently has no property-testing tool; add Hypothesis to the development test dependencies if needed. Generate arbitrary text lines and assert that marker lines are always reported, non-marker lines are not reported, and adding unrelated lines preserves existing findings. Use the smallest pure helper possible so the properties do not require subprocesses.

Out of scope: resolving or rewriting conflict markers, scanning files that `taidy` did not select, and changing formatter behavior unrelated to conflict detection.

## Acceptance Criteria

- [ ] A property test over generated text lines proves every forbidden marker form is reported with the correct 1-based line number and non-marker lines are not reported.
- [ ] A property test proves inserting unrelated text before or after a finding preserves the original finding with its adjusted line number.
- [ ] Integration coverage proves `taidy` exits non-zero and prints `file:line` for a selected file containing a conflict marker, and that a Markdown file with a `=======` setext heading underline is not reported.

## Notes

The suggested implementation must first run the new regression test against the current implementation and record that it fails.

Merged from `TASK-20` (Chitty suggestion): a merge in Chitty committed a lone `<<<<<<< HEAD` line to `README.md` (`defcbf3`) and formatting and linting passed. Chitty `main` has no setext `=======` underline, and Chitty is adding the same check to its own `make check` (its `TASK-205`).

Decision 2026-11-22 (maintainer): ignore `=======` lines entirely.

## History

- 2026-11-13T17:50:38Z tidy-navy-dormouse → backlog
- 2026-11-22T11:05:52Z jolly-maroon-jay: changed notes
- 2026-11-22T12:48:45Z jolly-maroon-jay: changed description, acceptance criteria, notes
