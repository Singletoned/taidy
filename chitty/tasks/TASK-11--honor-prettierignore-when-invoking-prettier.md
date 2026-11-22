---
title: Honor `.prettierignore` when invoking Prettier
status: backlog
labels:
  - formatting
priority: high
created: 2026-11-13
---

## Description

Ensure every Prettier check and write performed by `taidy` honors a repository's `.prettierignore` when one exists, including when files are explicitly selected by a user. Preserve the existing tool priority and fallback behavior for files that are not ignored. Document the supported discovery and precedence behavior if it is not already clear.

Property testing: the repository currently has no property-testing tool; add Hypothesis to the development test dependencies if needed. Extract a pure selection/helper boundary where practical and generate sets of candidate paths plus ignore patterns. The property is that ignored paths are never passed to Prettier, non-ignored supported paths remain eligible, and adding an unrelated ignore pattern cannot remove an unrelated eligible path. Keep subprocess-specific assertions as focused integration tests because they depend on real Prettier behavior.

Out of scope: implementing a new ignore-pattern language, changing Prettier itself, or applying `.prettierignore` to non-Prettier tools unless their existing contract already requires it.

## Acceptance Criteria

- [ ] A property test over generated candidate paths and ignore configurations proves paths matched by `.prettierignore` are excluded from every Prettier invocation and unrelated supported paths remain eligible.
- [ ] Integration tests prove both Prettier check and write commands honor `.prettierignore`, including an explicitly selected ignored file, without changing behavior when no ignore file exists.
- [ ] Tests or documentation specify which repository root and ignore-file discovery rules are used, and existing adapter selector/fallback tests continue to pass.

## Notes

The suggested implementation must first run the new regression test against the current implementation and record that it fails.

Merged from `TASK-23` (echonomicon suggestion): `prettier` strips leading indentation from unfenced pasted output in `chitty/tasks/*.md`, so every `mate check` rewrites other agents' tickets. Honouring `.prettierignore` lets a project list `chitty/`; document that use. Skipping `chitty/` by default was rejected as tool-specific. Also check whether `prettier` already skips explicitly passed files listed in `.prettierignore`.

## History

- 2026-11-13T17:50:38Z tidy-navy-dormouse → backlog
- 2026-11-22T11:05:53Z jolly-maroon-jay: changed notes
