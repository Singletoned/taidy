---
title: Lowercase `taidy` name everywhere
status: todo
labels:
  - epic:public-face
depends_on:
  - TASK-43
  - TASK-44
created: 2026-12-17
moved_from: TASK-M39JVN
---

## Description

The project calls itself `Taidy` across its tracked files: the README, `PROJECT.md`, `AGENTS.md`, `DOCKER.md`, `CHANGELOG.md`, the planning docs, `LICENSE`, the `Dockerfile`, the `Makefile`, a workflow, CLI output (`taidy --help`, `taidy --version`, `taidy bootstrap`), docstrings, comments and test docstrings. One URL still uses the old repo name: `taidy/cli.py` (about line 2078) points at `https://github.com/Singletoned/tAIdy/pkgs/container/taidy`. Ed links this repository from his CV, so its GitHub page is what recruiters and hiring engineers see.

Change:

- Write the name as `taidy` wherever the project names itself, including at the start of a sentence and in `LICENSE` (`taidy contributors`).
- Point the stale URL at `https://github.com/singletoned/taidy/pkgs/container/taidy`.
- Add a unit test that runs this scan and fails if it finds anything:
  `git grep -I -n -w -e Taidy -e tAIdy -- ':!chitty' ':!tests/sample_files'`
  `-w` matches whole words only (word characters are letters, digits and `_`), so identifiers such as the class `TestTaidyIgnore` stay as they are; `-I` skips binary files. The test reports the matching lines, and fails loudly if `git grep` itself errors (exit status above 1). Its own source must not trip the scan, and neither may the metadata test from `TASK-43`: update that test to expect the lowercase prefixes.

Already correct, no change: the GitHub description and the PyPI summary do not contain the name, and every other `github.com` and `ghcr.io` URL is already lowercase.

This ticket waits for `TASK-43` (rewrites the summary lines in `taidy/__init__.py` and `taidy/cli.py`, and adds a test of them) and `TASK-44` (rewrites the test step of `.github/workflows/docker-publish.yml`), so their edits do not conflict with this one.

Out of scope: the PyPI author and summary text (`TASK-43`), moving files (`TASK-49`), and the `chitty/` task files.

No property test: the check scans repository files for two fixed words, and `git grep -w` already defines the word rule.

## Acceptance Criteria

- [ ] `tests/unit/test_project_name.py` `TestProjectName` fails on the current `main` and passes after the change; run it with `python -m unittest tests.unit.test_project_name`.
- [ ] `taidy --help` and `taidy --version` print `taidy`, not `Taidy`; the URL in `taidy/cli.py` reads `https://github.com/singletoned/taidy/pkgs/container/taidy`; the scan command in the description prints nothing; and `make check` and `make format` pass.

## Notes

### 2026-12-17T18:44:51Z intrepid-amber-dormouse

Suggestion origin: /Users/singletoned/src/singletoned/cv

## History

- 2026-12-17T18:44:51Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:51Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:36Z intrepid-amber-dormouse: changed labels, description
- 2026-12-17T18:45:36Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-M39JVN
- 2026-12-17T20:59:41Z plan-loop: changed owner
- 2026-12-17T20:59:41Z plan-loop to-plan → planning
- 2026-12-17T21:00:31Z plan-loop: changed title, labels, dependencies, description, acceptance criteria
- 2026-12-17T21:00:33Z plan-loop: changed labels
- 2026-12-17T21:00:40Z plan-loop planning → cold-read
- 2026-12-17T21:01:07Z plan-loop: cold read
- 2026-12-17T21:01:08Z plan-loop cold-read → planning
- 2026-12-17T21:01:28Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:01:30Z plan-loop planning → cold-read
- 2026-12-17T21:01:52Z plan-loop: cold read
- 2026-12-17T21:01:53Z plan-loop cold-read → planning
- 2026-12-17T21:01:57Z plan-loop: changed description
- 2026-12-17T21:01:57Z plan-loop planning → to-approve
- 2026-12-17T21:02:21Z plan-loop: changed owner
- 2026-12-17T21:19:19Z human to-approve → todo
