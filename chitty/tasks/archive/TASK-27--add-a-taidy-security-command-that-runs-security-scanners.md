---
title: Add a `taidy security` command that runs security scanners
status: backlog
created: 2026-11-22
---

## Description

From the Chitty planning session, 2026-11-11. Chitty wants an occasional security audit of its `main` that turns findings into tickets. The scanners are not specific to Chitty, and taidy already ships its tools in a Docker image, so the scanners would need no system installs (trivy in particular).

Proposal:

- `taidy security [PATH]` runs bandit (Python), pip-audit (locked Python dependencies), `npm audit` (when there is a `package-lock.json`) and trivy (`fs --scanners vuln,secret,misconfig`). Later, checkov when a repository has containers or infrastructure code.
- `--json` prints one list of findings, each with `tool`, `rule` (or vulnerability ID), `file`, `line` (where known) and `message`, so callers can key and de-duplicate them. Without `--json`, a readable summary.
- Exit 0 when the scanners ran, whether or not they found anything; non-zero only if a scanner fails to run.

Chitty's side (its TASK-291) only reads `taidy security --json` and sends each new finding to its inbox as a suggestion.

## Notes

Suggestion origin: chitty

## Summary

Duplicate of `TASK-14`; details merged into its notes.

## History

- 2026-11-22T11:05:04Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:04Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:17Z jolly-maroon-jay: changed summary
- 2026-11-22T11:06:18Z jolly-maroon-jay backlog → archived
