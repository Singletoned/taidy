---
title: taidy needs two runs to reach a stable format
status: planning
labels:
  - formatting
priority: high
created: 2026-12-17
moved_from: TASK-ZQF3W9
---

## Description

In circuitry on 2026-12-09, one run of taidy (mate format) changed src/circuitry/venue_tickets.py by wrapping implicitly concatenated strings in parentheses (a ruff fix) but left them unformatted; a second run then reflowed the same lines onto separate indented lines. So a formatter run followed by a commit, then mate check, produced new diffs. Expected: one taidy run reaches a fixed point (e.g. run ruff format again after ruff check --fix, or loop until no change). Cost: an extra commit rebuild and the risk of formatter changes landing inside an unrelated commit.

## Notes

### 2026-12-17T18:44:46Z intrepid-amber-dormouse

Suggestion origin: circuitry

## History

- 2026-12-17T18:44:45Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:46Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:51Z intrepid-amber-dormouse: changed labels, priority
- 2026-12-17T18:45:51Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-ZQF3W9
- 2026-12-17T18:48:52Z intrepid-amber-dormouse to-plan → planning
