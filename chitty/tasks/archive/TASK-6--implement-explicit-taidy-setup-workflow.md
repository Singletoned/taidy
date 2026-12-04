---
title: Implement explicit taidy setup workflow
status: backlog
labels:
  - agent-first
  - setup
  - epic:TASK-1
priority: high
depends_on:
  - TASK-5
created: 2026-08-04
---

## Description

Cancelled by the maintainer: do not implement `taidy setup`, its persisted configuration, tool providers, or bootstrap retirement. Keep `taidy bootstrap`; pinned and verified runtime downloads remain required by `RELEASE_READINESS_PLAN.md`.

## Acceptance Criteria

- [ ] Setup analyzes the project and presents proposed tools and installation target before provisioning.
- [ ] First interactive setup asks for a target; non-interactive setup with no saved policy requires an explicit target.
- [ ] Global, Taidy-managed-directory, and project-local targets are mutually exclusive.
- [ ] Normal format/lint commands never create config or install tools.

## Notes

Backlog.md ID: TASK-1.5

2026-10-29 review: moved to backlog. Direction is unresolved: `RELEASE_READINESS_PLAN.md` step 1 keeps `bootstrap` with pinned, verified downloads, while `PROJECT.md` and this chain replace it with `taidy setup` and INI config (config support was removed in `87a0ea5`). Decide the direction, then rewrite as smaller tickets.

Maintainer decision: kill `taidy setup`. This supersedes the previous setup-versus-bootstrap blocker. `PROJECT.md` is suggestive guidance, not a binding specification.

## Summary

Cancelled, not implemented. The maintainer rejected the setup proposal. No acceptance verification is claimed.

## History

- 2026-08-04 → todo
- 2026-10-29 todo → backlog
- 2026-11-13T22:42:41Z mellow-ochre-heron: changed description, notes, summary; wrote the plan
- 2026-11-13T22:42:41Z mellow-ochre-heron backlog → archived
