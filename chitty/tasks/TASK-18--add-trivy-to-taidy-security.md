---
title: Add trivy to `taidy security`
status: backlog
labels:
  - security
depends_on:
  - TASK-15
parent: TASK-14
created: 2026-11-22
---

## Description

Run `trivy fs --scanners vuln,secret,misconfig` under the `TASK-14` contract, and install a pinned trivy release in the Docker image. Decide when planning whether trivy secret findings duplicate the TruffleHog scan in `lint`, and how the trivy vulnerability database download behaves offline.

## History

- 2026-11-22T09:59:02Z jolly-maroon-jay → backlog
- 2026-11-22T09:59:10Z jolly-maroon-jay: changed description
