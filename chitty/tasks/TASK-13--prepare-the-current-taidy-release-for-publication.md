---
title: Prepare the current Taidy release for publication
status: todo
labels:
  - release
priority: high
depends_on:
  - TASK-24
created: 2026-11-13
---

## Description

Make the current Taidy repository ready for a versioned PyPI release that downstream projects can declare as a development dependency. Confirm the current implementation, with TruffleHog removed (`TASK-24`), is the intended release content; choose and apply the next version consistently; update release-facing documentation and changelog; run the project's required checks and packaging validation; and produce the exact publish commands and artifacts for human approval. Do not publish to PyPI or push a remote without explicit approval.

The release must not silently ship a package that ignores explicit paths, mishandles `CLAUDE.md` symlinks, or still runs TruffleHog. Verify the built wheel and source distribution in a clean environment using the installed console script.

Property testing: no new property test is required for the release mechanics; this ticket is a fixed release checklist and external-package verification task. Existing property/regression coverage from implementation tickets must pass.

## Acceptance Criteria

- [ ] The package version, changelog, and user-facing release metadata agree, the source distribution and wheel build successfully, and a clean-environment install exposes `taidy`.
- [ ] The full project check suite passes, including formatter, linter, typecheck, unit tests and Docker tests, and the built package contains no TruffleHog code (`TASK-24`).
- [ ] A release note records the exact artifacts, checks, and publish commands; no publish or remote push occurs as part of the ticket.

## Notes

This ticket is preparation only. A human must approve publication after the artifacts and checks are reviewed.

Merged from `TASK-25` (echonomicon suggestion): echonomicon `TASK-42` waits on this release to put `taidy` in its `dev` extra. PyPI 0.1.0 prints `No supported files provided` on `taidy .`; GitHub `main` at `87a0ea5` (0.1.2) exits 2 on a `CLAUDE.md` symlink. The release must include the symlink fix and a version bump so local and published 0.1.2 do not differ.

## History

- 2026-11-13T17:50:39Z tidy-navy-dormouse → backlog
- 2026-11-22T11:05:53Z jolly-maroon-jay: changed notes
- 2026-11-22T11:22:05Z jolly-maroon-jay: changed dependencies, description, acceptance criteria
- 2026-12-04T22:47:50Z jolly-zinc-zander backlog → todo
