---
title: Add pip-audit to `taidy security`
status: backlog
labels:
  - security
  - epic:TASK-14
depends_on:
  - TASK-15
created: 2026-11-22
---

## Description

Run pip-audit on locked Python dependencies under the `TASK-14` contract, and install it in the Docker image. Decide when planning which lock files count (`uv.lock`, `requirements*.txt`, `pylock.toml`) and how to map a vulnerability with no file line (`line` is `null`).

## History

- 2026-11-22T09:59:00Z jolly-maroon-jay → backlog
