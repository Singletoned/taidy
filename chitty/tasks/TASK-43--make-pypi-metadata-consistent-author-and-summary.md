---
title: "Make PyPI metadata consistent: author and summary"
status: planning
labels:
  - epic:public-face
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-B6Z79H
---

## Description

Give the project one summary sentence and use it in `pyproject.toml` `description`, the README opening sentence, and (via `TASK-45`) the GitHub About box. Set the `pyproject.toml` author to Ed Singleton.

Today they disagree: `pyproject.toml` says `Smart linter/formatter with automatic tool detection` with author `singletoned`; the README opens `A conservative linter/formatter for AI-agent and developer workflows...`; GitHub says `Formatter/Linter designed to work well with AI Agents`. PyPI (0.1.0) shows the `pyproject.toml` values and only changes on the next release.

Context: Ed promotes this repository on his CV, so its GitHub and PyPI pages are what recruiters and hiring engineers see.

## Notes

### 2026-12-17T18:44:48Z intrepid-amber-dormouse

Suggestion origin: /Users/singletoned/src/singletoned/cv

## History

- 2026-12-17T18:44:48Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:48Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:46Z intrepid-amber-dormouse: changed labels, description
- 2026-12-17T18:45:46Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-B6Z79H
- 2026-12-17T20:56:42Z plan-loop: changed owner
- 2026-12-17T20:56:42Z plan-loop to-plan → planning
