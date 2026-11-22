---
title: Release current taidy so projects can declare it as a dependency
status: backlog
created: 2026-11-22
---

## Description

Requested from `echonomicon`, whose `TASK-42` wants `taidy` in its `dev` extra rather than relying on a global install. Neither public version works there. PyPI has only 0.1.0: `taidy .` prints `No supported files provided`, changes nothing, and would make `make format` silently do nothing. GitHub `main` (`87a0ea5`, version 0.1.2) exits 2 on `Explicitly specified pattern "CLAUDE.md" is a symbolic link`, and `CLAUDE.md` symlinks to `AGENTS.md` by convention across these projects. The local checkout at `5200fe0` exits 0, but is 23 commits ahead of `origin/main` with the same version number. Needed: push those commits, bump the version, and publish to PyPI. `TASK-42` can then depend on that version.

## Notes

Suggestion origin: echonomicon

## Summary

Duplicate of `TASK-13`; details merged into its notes.

## History

- 2026-11-22T11:05:03Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:03Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:15Z jolly-maroon-jay: changed summary
- 2026-11-22T11:06:15Z jolly-maroon-jay backlog → archived
