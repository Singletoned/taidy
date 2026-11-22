---
title: Make mate release the entry point for Taidy releases
status: backlog
created: 2026-11-22
---

## Description

Today .github/workflows/publish.yml is triggered by publishing a GitHub release and rewrites the package version during the build; the separate Docker workflow can push versioned images before release checks pass. Follow the Chitty release pattern: add a PHONY Makefile release target with a required version argument (also usable as make release VERSION=x.y.z). Prepare and check the committed version in a temporary worktree, push the release commit and vX.Y.Z tag atomically, and wait for the exact tag workflow. Have CI reject mismatches among the tag, package metadata, and installed CLI version; publish verified distributions and gate versioned Docker images on release checks. Make the GitHub release an output. Retain publish.yml and the release environment for the existing PyPI Trusted Publisher where possible. Keep main image builds separate. Test with disposable storage and do not publish as part of implementation.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/make-mate

## History

- 2026-11-22T11:05:02Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:02Z jolly-maroon-jay: changed notes
