---
title: Define INI setup configuration contract
status: backlog
labels:
  - agent-first
  - setup
  - epic:TASK-1
priority: high
depends_on:
  - TASK-4
created: 2026-08-04
---

## Description

Cancelled by the maintainer: do not implement `taidy setup` or its persisted configuration. Keep `taidy bootstrap`; pinned and verified runtime downloads remain required by `RELEASE_READINESS_PLAN.md`.

## Acceptance Criteria

- [ ] Configuration uses configparser and remains compatible with Python 3.8.
- [ ] User configuration is default and project configuration is explicit and opt-in.
- [ ] Malformed or ambiguous configuration produces actionable errors without fallback to another target.
- [ ] Tests cover schema validation, precedence, path selection, and conflicting flags.

## Notes

Backlog.md ID: TASK-1.4

2026-10-29 review: moved to backlog. Direction is unresolved: `RELEASE_READINESS_PLAN.md` step 1 keeps `bootstrap` with pinned, verified downloads, while `PROJECT.md` and this chain replace it with `taidy setup` and INI config (config support was removed in `87a0ea5`). Decide the direction, then rewrite as smaller tickets.

Maintainer decision: kill `taidy setup`. This supersedes the previous setup-versus-bootstrap blocker. `PROJECT.md` is suggestive guidance, not a binding specification.

## Summary

Cancelled, not implemented. The maintainer rejected the setup proposal. No acceptance verification is claimed.

## History

- 2026-08-04 → todo
- 2026-10-29 todo → backlog
- 2026-11-13T22:42:19Z mellow-ochre-heron backlog → archived
- 2026-11-13T22:42:26Z mellow-ochre-heron: changed description, notes, summary; wrote the plan
