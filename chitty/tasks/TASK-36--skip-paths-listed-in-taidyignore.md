---
title: Skip paths listed in `.taidyignore`
status: todo
labels:
  - formatting
created: 2026-12-05
---

## Description

Taidy needs a way to leave some files alone that does not depend on each tool's own config. Here, the deliberately badly formatted files in `tests/sample_files/` must survive `make format`. mdformat's own exclude setting works only on Python 3.13+, and Taidy supports 3.8.

Add a root-level `.taidyignore` file in gitignore syntax. During directory discovery (`discover_files_in_directory` in `taidy/cli.py`), skip every path it matches, in the same way Git-ignored paths are skipped today. Let Git do the matching rather than writing a pattern parser. For example, run `git ls-files --cached --others --ignored --exclude-from=.taidyignore -z` from the Git root, or use `git check-ignore --no-index` with `core.excludesFile` set to `.taidyignore`. Pick whichever matches directories correctly; directory matching is the bug `TASK-12` fixed for `.gitignore`.

- Read only `<git root>/.taidyignore`. Nested `.taidyignore` files are out of scope.
- Outside a Git repository, `.taidyignore` is not read. That matches `.gitignore` handling today.
- Explicit file paths on the command line are processed even when `.taidyignore` matches them, as explicit Git-ignored files are today.
- If Git fails while reading `.taidyignore`, raise the same kind of error `get_git_ignored_files` raises. Do not ignore the failure.

Maintainer decision (2026-12-05): Taidy must still format `chitty/` and the rest of the repository. Do not list `chitty/`, `AGENTS.md` or `chitty.toml` in `.taidyignore`. If Chitty writes badly formatted files, the format check should say so.

Out of scope: per-tool ignore files such as `.prettierignore`, which keep working as they do now.

## Acceptance Criteria

- [ ] New integration test: in a temporary Git repository with `.taidyignore` listing `fixtures/` and `skip.py`, `taidy --json format .` leaves `fixtures/bad.py` and `skip.py` byte-for-byte unchanged and does not list them as processed, while it formats `app.py`. The test fails before the change.
- [ ] New integration test: `taidy format fixtures/bad.py` given explicitly still formats that file, matching how explicit Git-ignored paths behave today.
- [ ] New unit test: a repository with no `.taidyignore` discovers the same files as before (regression test).
- [ ] This repository has a `.taidyignore` listing `tests/sample_files/`; `make format` leaves every file in `tests/sample_files/` unchanged; `README.md` and `AGENTS.md` document the file; `make test` and `make typecheck` pass.

## History

- 2026-12-05T10:20:01Z sunny-ginger-crane → todo
