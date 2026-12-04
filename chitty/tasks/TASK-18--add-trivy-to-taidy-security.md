---
title: Add trivy to `taidy security`
status: backlog
labels:
  - security
  - epic:TASK-14
depends_on:
  - TASK-15
created: 2026-11-22
---

## Description

Run `trivy fs --scanners vuln,secret,misconfig` under the `TASK-14` contract, and install a pinned trivy release in the Docker image. trivy secret scanning replaces TruffleHog, removed by `TASK-24`; confirm when planning that it never sends file contents off the machine, and decide how the trivy vulnerability database download behaves offline.

## History

- 2026-11-22T09:59:02Z jolly-maroon-jay → backlog
- 2026-11-22T09:59:10Z jolly-maroon-jay: changed description
- 2026-11-22T11:22:07Z jolly-maroon-jay: changed description
