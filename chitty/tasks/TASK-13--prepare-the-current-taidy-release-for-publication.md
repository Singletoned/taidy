---
title: Prepare the current Taidy release for publication
status: backlog
labels:
  - release
priority: high
created: 2026-11-13
---

## Description

Make the current Taidy repository ready for a versioned PyPI release that downstream projects can declare as a development dependency. Confirm the current implementation, including the updated TruffleHog integration, is the intended release content; choose and apply the next version consistently; update release-facing documentation and changelog; run the project's required checks and packaging validation; and produce the exact publish commands and artifacts for human approval. Do not publish to PyPI or push a remote without explicit approval.

The release must not silently ship a package that ignores explicit paths, mishandles `CLAUDE.md` symlinks, or regresses the TruffleHog-version fix. Verify the built wheel and source distribution in a clean environment using the installed console script.

Property testing: no new property test is required for the release mechanics; this ticket is a fixed release checklist and external-package verification task. Existing property/regression coverage from implementation tickets must pass.

## Acceptance Criteria

- [ ] The package version, changelog, and user-facing release metadata agree, the source distribution and wheel build successfully, and a clean-environment install exposes `taidy`.
- [ ] The full project check suite passes, including formatter, linter, typecheck, unit tests, and relevant Docker security coverage; the TruffleHog version used by tests and packaging is verified as the fixed version.
- [ ] A release note records the exact artifacts, checks, and publish commands; no publish or remote push occurs as part of the ticket.

## Notes

This ticket is preparation only. A human must approve publication after the artifacts and checks are reviewed.

## History

- 2026-11-13T17:50:39Z tidy-navy-dormouse → backlog
