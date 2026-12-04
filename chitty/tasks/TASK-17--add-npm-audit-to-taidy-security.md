---
title: Add `npm audit` to `taidy security`
status: backlog
labels:
  - security
  - epic:TASK-14
depends_on:
  - TASK-15
created: 2026-11-22
---

## Description

Run `npm audit --json` when PATH holds a `package-lock.json`, under the `TASK-14` contract. npm is already in the Docker image. Decide when planning how to treat network failure, since `npm audit` queries the registry.

## History

- 2026-11-22T09:59:01Z jolly-maroon-jay → backlog
