---
title: Forward `--json` and other global flags through `taidy docker`
status: backlog
labels:
  - security
parent: TASK-14
created: 2026-11-22
---

## Description

`main()` in `taidy/cli.py` strips `--json`, `--quiet`, `--verbose` and `--dry-run` before the `docker` branch, and `docker_run` receives only the remaining arguments, so `taidy docker --json lint .` and `taidy docker --json security .` lose `--json` inside the container. Chitty `TASK-291` needs `taidy docker --json security .` to print JSON. Found while planning `TASK-15`.

## History

- 2026-11-22T10:01:29Z jolly-maroon-jay → backlog
