---
title: "CI: check workflow on push and pull request"
status: done
labels:
  - ci
  - epic:public-face
priority: high
created: 2026-12-17
moved_from: TASK-VV7JCJ
---

## Description

The repo has no workflow that runs the tests on push or pull request; only `publish.yml` (on GitHub releases) and `docker-publish.yml` exist. Ed promotes this repo on his CV, and the README badge ticket `TASK-51` needs a check workflow to show.

Wanted: a new workflow, named so a status badge reads sensibly (for example `Check`), that runs on push to `main` and on pull requests. It installs with `uv` from `uv.lock` and runs `make test` and `make typecheck`, on the oldest Python that `requires-python` allows (3.8) and the newest stable Python. Use action releases that run on Node 24. `make typecheck` runs `uv run mypy`, but `mypy` is not declared: add it to the `dev` dependency group (versions that support each Python, as `uv lock` resolves them) and update `uv.lock`.

Out of scope: `make check` (it runs `taidy lint .`, which needs the full external tool set, and `ty`), Docker tests, and changing `publish.yml`. If tests fail on Python 3.8, stop and return the ticket to `to-plan` with the failures; dropping 3.8 support is Ed's decision.

## Acceptance Criteria

- [x] `actionlint` passes on the new workflow, and it runs `make test` and `make typecheck` on push to `main` and on pull requests, on Python 3.8 and the newest stable Python.
- [x] Both Python versions pass `make test` and `make typecheck` locally, each in a fresh environment (for example `UV_PROJECT_ENVIRONMENT` set to a new directory and `UV_PYTHON` to the version), with `uv run python --version` showing the expected interpreter.

## Plan

Add mypy to the dev dependency group and lock compatible versions, then validate tests and type checking in fresh Python 3.8 and 3.15 environments. Add a Node 24-based GitHub Actions matrix workflow, validate it with actionlint, format, and commit.

## Notes

### 2026-12-17T19:27:55Z mellow-pearl-badger

Not started: `main` fails the check: check exited with status 2; output in `.worktrees/task-57/.chitty/check.log` (saved in `/Users/singletoned/src/singletoned/taidy/.git/chitty/run/TASK-57-20261217192742027571Z.log`)

### 2026-12-17T20:41:29Z intrepid-bronze-stoat

Not started: `main` fails the check: check exited with status 2; output in `.worktrees/task-57/.chitty/check.log` (saved in `/Users/singletoned/src/singletoned/taidy/.git/chitty/run/TASK-57-20261217204119902756Z.log`)

### 2026-12-17T20:45:47Z brisk-bronze-kestrel

Not started: `main` fails the check: check exited with status 2; output in `.worktrees/task-57/.chitty/check.log` (saved in `/Users/singletoned/src/singletoned/taidy/.git/chitty/run/TASK-57-20261217204500442431Z.log`)

### 2026-12-17T20:51:02Z upbeat-coral-raven

Decided: newest stable Python -> 3.15, because Python 3.15.1 is installed as a stable release.

### 2026-12-17T20:52:17Z upbeat-coral-raven

Decided: cap mypy below 1.15, because newer mypy ignores the configured Python 3.8 target while exiting successfully; 1.14.1 checks that target on both interpreters.

### 2026-12-17T20:54:44Z quick-umber-falcon

Reviewed: Workflow and dependency changes meet the criteria.
1: pass - `actionlint .github/workflows/check.yml` exits 0; workflow inspection confirms push to main, pull requests, the 3.8/3.15 matrix, locked sync and both make targets.
2: pass - Fresh UV_PROJECT_ENVIRONMENT directories with UV_PYTHON=3.8 and 3.15: `uv sync --locked`, `uv run python --version`, `make test`, and `make typecheck` all passed; interpreters were 3.8.20 and 3.15.1.

## Summary

Added a Check workflow for Python 3.8 and 3.15 with locked uv dependencies, tests and type checking. Both versions passed locally in fresh environments; actionlint passed. Mypy is capped to retain Python 3.8 target support.

## History

- 2026-12-17T18:50:58Z intrepid-amber-dormouse → to-plan
- 2026-12-17T18:51:04Z intrepid-amber-dormouse: changed acceptance criteria
- 2026-12-17T18:52:25Z intrepid-amber-dormouse to-plan → planning
- 2026-12-17T18:52:30Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:52:48Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:52:49Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:53:16Z intrepid-amber-dormouse: changed description
- 2026-12-17T18:53:17Z intrepid-amber-dormouse: changed acceptance criteria
- 2026-12-17T18:53:21Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:53:45Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:53:46Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:55:55Z intrepid-amber-dormouse planning → todo
- 2026-12-17T18:55:57Z intrepid-amber-dormouse: renumbered from TASK-VV7JCJ
- 2026-12-17T19:27:42Z mellow-pearl-badger todo → doing
- 2026-12-17T19:27:55Z mellow-pearl-badger: changed notes
- 2026-12-17T19:27:55Z mellow-pearl-badger doing → todo
- 2026-12-17T20:41:20Z intrepid-bronze-stoat todo → doing
- 2026-12-17T20:41:29Z intrepid-bronze-stoat: changed notes
- 2026-12-17T20:41:29Z intrepid-bronze-stoat doing → todo
- 2026-12-17T20:45:01Z brisk-bronze-kestrel todo → doing
- 2026-12-17T20:45:47Z brisk-bronze-kestrel: changed notes
- 2026-12-17T20:45:47Z brisk-bronze-kestrel doing → todo
- 2026-12-17T20:50:16Z upbeat-coral-raven todo → doing
- 2026-12-17T20:50:42Z upbeat-coral-raven: ran work with agent_command
- 2026-12-17T20:51:02Z upbeat-coral-raven: changed notes; wrote the plan
- 2026-12-17T20:52:17Z upbeat-coral-raven: changed notes
- 2026-12-17T20:52:40Z upbeat-coral-raven: changed owner, summary; ticked acceptance criteria
- 2026-12-17T20:52:40Z upbeat-coral-raven doing → review
- 2026-12-17T20:53:56Z quick-umber-falcon: ran review with agent_command
- 2026-12-17T20:54:44Z quick-umber-falcon: changed notes
- 2026-12-17T20:54:44Z quick-umber-falcon review → done
