---
title: "Project summary and author: one consistent version"
status: done
labels:
  - epic:public-face
created: 2026-12-17
moved_from: TASK-B6Z79H
---

## Description

The project describes itself in several places, and they disagree. Recruiters and hiring engineers see the PyPI and GitHub pages, because Ed links this repository from his CV.

Today:

- `pyproject.toml` `description`, `taidy/__init__.py` (module docstring and `__description__`), the `taidy/cli.py` module docstring and the first line of `taidy --help` say `Smart linter/formatter with automatic tool detection`.
- The README opens with `A conservative linter/formatter for AI-agent and developer workflows.`
- `pyproject.toml` `authors` and `taidy/__init__.py` `__author__` say `singletoned`.

Change:

- Use one summary sentence everywhere listed above: `A conservative linter/formatter for AI-agent and developer workflows` (the README's current first sentence after the title; the README keeps its full stop and the text that follows it). The person can change the wording at approval.
- Set the author to `Ed Singleton` in `pyproject.toml` `authors` and `__author__`. Do not add an email address.
- Add a unit test that fails if these copies drift apart again.

Out of scope: publishing a release to PyPI (PyPI shows 0.1.0 and only changes on the next release); the GitHub About box (`TASK-45`, done by a person after this ticket); other README text.

No property test: the input is a fixed set of files and strings.

## Acceptance Criteria

- [x] A new unit test in `tests/unit/test_project_metadata.py` shows that the summary is the same in every copy: `pyproject.toml` `description` and `taidy.__description__` equal it exactly; the README's first sentence after the title, the first line of `taidy --help` and the `taidy` and `taidy.cli` module docstrings equal it once their fixed parts (the full stop, the `Taidy - ` or `Taidy CLI - ` prefix) are removed. It also shows that `pyproject.toml` `authors` and `taidy.__author__` both name `Ed Singleton`. It fails before the change.
- [x] `git grep -n "Smart linter/formatter" -- ':!chitty' ':!CHANGELOG.md'` prints nothing.
- [x] `make check` passes.

## Plan

Add a metadata consistency unit test and verify it fails against the current copies; update the summary and author, then format and run the project checks.

## Notes

### 2026-12-17T21:21:07Z eager-maroon-urchin

Before the fix, the new metadata test failed for all five outdated summary copies and the old author (six failures).

### 2026-12-17T21:22:36Z eager-maroon-urchin

Repository-wide format and lint reported only two files in this worktree; the new test was also formatted explicitly. Reported discovery as an improvement suggestion.

### 2026-12-17T21:24:57Z tidy-silver-lapwing

Reviewed: Metadata is consistent and the checks pass.
1: pass - make check runs the new metadata test successfully. In a detached merge-base worktree, running python -m unittest discover -s tests/unit -p test_project_metadata.py -v with the new test failed on the old description and help text (3 failures).
2: pass - git grep -n "Smart linter/formatter" -- ':!chitty' ':!CHANGELOG.md' printed nothing.
3: pass - make check completed successfully: 71 unit tests, 20 integration tests, lint and typecheck.

## Summary

Aligned the project summary and author across package metadata, docstrings and CLI help; added a consistency test. The test failed before the fix; make check and make typecheck passed.

## History

- 2026-12-17T18:44:48Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:48Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:46Z intrepid-amber-dormouse: changed labels, description
- 2026-12-17T18:45:46Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-B6Z79H
- 2026-12-17T20:56:42Z plan-loop: changed owner
- 2026-12-17T20:56:42Z plan-loop to-plan → planning
- 2026-12-17T20:57:20Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T20:57:26Z plan-loop planning → cold-read
- 2026-12-17T20:57:51Z plan-loop: cold read
- 2026-12-17T20:57:52Z plan-loop cold-read → planning
- 2026-12-17T20:57:59Z plan-loop: changed description, acceptance criteria
- 2026-12-17T20:58:01Z plan-loop planning → cold-read
- 2026-12-17T20:58:18Z plan-loop: cold read
- 2026-12-17T20:58:19Z plan-loop cold-read → planning
- 2026-12-17T20:58:23Z plan-loop planning → to-approve
- 2026-12-17T20:58:39Z plan-loop: changed owner
- 2026-12-17T21:18:40Z human to-approve → todo
- 2026-12-17T21:20:10Z eager-maroon-urchin todo → doing
- 2026-12-17T21:20:23Z eager-maroon-urchin: ran work with agent_command
- 2026-12-17T21:20:33Z eager-maroon-urchin: wrote the plan
- 2026-12-17T21:21:07Z eager-maroon-urchin: changed notes
- 2026-12-17T21:22:36Z eager-maroon-urchin: changed notes
- 2026-12-17T21:22:38Z eager-maroon-urchin: changed summary
- 2026-12-17T21:22:51Z eager-maroon-urchin: changed owner
- 2026-12-17T21:22:51Z eager-maroon-urchin doing → review
- 2026-12-17T21:24:26Z tidy-silver-lapwing: ran review with agent_command
- 2026-12-17T21:24:57Z tidy-silver-lapwing: changed notes; ticked acceptance criteria
- 2026-12-17T21:24:57Z tidy-silver-lapwing review → done
