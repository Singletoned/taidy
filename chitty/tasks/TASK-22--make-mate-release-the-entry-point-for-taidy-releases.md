---
title: Make mate release the entry point for Taidy releases
status: backlog
labels:
  - release
created: 2026-11-22
---

## Description

Today .github/workflows/publish.yml is triggered by publishing a GitHub release and rewrites the package version during the build; the separate Docker workflow can push versioned images before release checks pass. Follow the Chitty release pattern: add a PHONY Makefile release target with a required version argument (also usable as make release VERSION=x.y.z). Prepare and check the committed version in a temporary worktree, push the release commit and vX.Y.Z tag atomically, and wait for the exact tag workflow. Have CI reject mismatches among the tag, package metadata, and installed CLI version; publish verified distributions and gate versioned Docker images on release checks. Make the GitHub release an output. Retain publish.yml and the release environment for the existing PyPI Trusted Publisher where possible. Keep main image builds separate. Test with disposable storage and do not publish as part of implementation.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/make-mate

Relation to `TASK-13`: that ticket prepares the current release by hand; this one builds the release mechanism. Too large for one ticket: split when planning (Makefile target and worktree prep; CI version-mismatch check; tag-triggered publish; gating versioned Docker images).

### 2026-12-17T18:46:08Z intrepid-amber-dormouse

Triage 2026-12-17: `TASK-46` (from the CV review) also asks that each release creates a GitHub Release with the CHANGELOG notes. Include that when splitting this ticket.

## History

- 2026-11-22T11:05:02Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:02Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:41Z jolly-maroon-jay: changed labels, notes
- 2026-12-17T18:46:08Z intrepid-amber-dormouse: changed notes
