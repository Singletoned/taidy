---
title: Confirm CI is green on GitHub
status: backlog
labels:
  - ci
  - epic:public-face
  - owner:human
depends_on:
  - TASK-44
  - TASK-57
created: 2026-12-17
moved_from: TASK-KTQP89
---

## Description

After the Docker workflow fix (`TASK-44`) and the check workflow (`TASK-57`) land, push `main` and confirm on GitHub that both workflows pass on that push and on a test pull request, and that the repo page shows a green tick. Run `gh run list -L 5` to see the results. If a run fails, send its log back to the matching ticket.

## History

- 2026-12-17T18:51:05Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:55:57Z intrepid-amber-dormouse: renumbered from TASK-KTQP89
