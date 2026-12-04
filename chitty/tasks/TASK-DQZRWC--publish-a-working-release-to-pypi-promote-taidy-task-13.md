---
title: Publish a working release to PyPI (promote taidy TASK-13)
status: dropped
created: 2026-12-04
provisional: true
---

## Description

echonomicon TASK-42 wants `taidy` in its `dev` extra so `mate format` works on a clean clone without a global install. It cannot: PyPI has only `0.1.0`, which rejects `.` with `No supported files provided`; GitHub `main` (`87a0ea5` when last checked on 2026-11-05) exits 2 on a `CLAUDE.md` symlink; the local checkout works but was 23 commits ahead of GitHub. Your backlog already has TASK-13 "Prepare the current Taidy release for publication". Please promote it, and push `main` so a git dependency also works. Done when `uv add --optional dev taidy` gives a version that formats a repo containing a symlinked `CLAUDE.md`.

## Notes

### 2026-12-04T22:37:05Z jolly-zinc-zander

Suggestion origin: echonomicon

## Summary

Duplicate of TASK-13 (release preparation), now promoted to todo.

## History

- 2026-12-04T22:37:05Z jolly-zinc-zander → backlog
- 2026-12-04T22:37:05Z jolly-zinc-zander: changed notes
- 2026-12-04T22:47:48Z jolly-zinc-zander: changed summary
- 2026-12-04T22:47:48Z jolly-zinc-zander backlog → dropped
