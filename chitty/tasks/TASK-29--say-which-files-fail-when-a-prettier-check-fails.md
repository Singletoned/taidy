---
title: Say which files fail when a Prettier check fails
status: backlog
labels:
  - bug
created: 2026-11-22
---

## Description

Every Prettier check adapter passes `--log-level error` (`taidy/cli.py`, around lines 769, 828, 871-991). With that level, `prettier --check` prints nothing for a file that is not formatted, because it reports those as warnings. So `taidy lint` exits 1 with no output, and the user cannot tell which file or tool failed.

Seen 2026-11-22 in `make check` on the `task-21` worktree: `taidy lint .` exited 1 silently; running `prettier --check` by hand showed `[warn] chitty/tasks/TASK-21--...md`. Expected: a failing check names each failing file, for example by using `--log-level warn` for `--check` commands or by reporting the failing tool and files when it exits non-zero with no output.

## History

- 2026-11-22T12:49:11Z jolly-maroon-jay → backlog
