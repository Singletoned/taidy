---
title: "CI: check workflow on push and pull request"
status: todo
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

- [ ] `actionlint` passes on the new workflow, and it runs `make test` and `make typecheck` on push to `main` and on pull requests, on Python 3.8 and the newest stable Python.
- [ ] Both Python versions pass `make test` and `make typecheck` locally, each in a fresh environment (for example `UV_PROJECT_ENVIRONMENT` set to a new directory and `UV_PYTHON` to the version), with `uv run python --version` showing the expected interpreter.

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
