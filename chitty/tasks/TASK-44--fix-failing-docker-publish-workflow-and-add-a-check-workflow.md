---
title: Fix failing Docker publish workflow and add a check workflow
status: planning
labels:
  - epic:public-face
priority: high
created: 2026-12-17
moved_from: TASK-BQK4DX
---

## Description

Context: Ed promotes this repository on his CV, so its GitHub page is what recruiters and hiring engineers see. It needs to look like a solid, maintained open-source project. Found in a review of github.com/singletoned on 2026-12-17. A standard public-project checklist is being written in chitty; follow it once it exists.

'Build and Publish Docker Image' has failed on every run since May 2026 (latest 2026-12-04), so the repo page shows a red cross. There is no test/check workflow on push/PR. Fix or remove the Docker workflow, and add a CI check workflow running the test suite. Also bump actions off Node 20 (deprecation warnings).

## Notes

### 2026-12-17T18:44:47Z intrepid-amber-dormouse

Suggestion origin: /Users/singletoned/src/singletoned/cv

### 2026-12-17T18:45:48Z intrepid-amber-dormouse

Triage: every run of `Build and Publish Docker Image` on `main` has failed since 2026-06 (latest 2026-12-17). Probably split when planning: (a) a check workflow running `make test` on push and PR; (b) fix or remove the Docker workflow; Node 20 action bumps go with whichever touches the file. Overlaps `TASK-22`, which wants versioned Docker images gated on release checks.

## History

- 2026-12-17T18:44:47Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:47Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:48Z intrepid-amber-dormouse: changed labels, priority, notes
- 2026-12-17T18:45:48Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-BQK4DX
- 2026-12-17T18:48:52Z intrepid-amber-dormouse to-plan → planning
