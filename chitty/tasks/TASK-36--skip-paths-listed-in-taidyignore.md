---
title: Skip paths listed in `.taidyignore`
status: done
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

## Plan

Add a failing nested-repository regression test, then use Git ignore matching over discovered paths so root patterns cover nested repositories; run formatting and checks.

## Notes

### 2026-12-05T10:41:12Z sunny-jade-wren

Decided: matching implementation -> git ls-files with --cached and --others, because it matches ignored tracked and untracked files including directory patterns without implementing gitignore syntax.

### 2026-12-05T10:41:40Z sunny-jade-wren

Before the fix, the new directory integration test failed: files_processed was 3 instead of 1; the explicit-file test passed.

### 2026-12-05T10:42:20Z sunny-jade-wren

make format mechanically reformatted chitty.toml; restored it because ticket branches must not change Chitty configuration. Fixture SHA-256 manifests matched before and after formatting.

### 2026-12-05T10:44:57Z nimble-ochre-stoat

Review failed (tests): Root ignore patterns fail to protect files inside a nested Git repository; add coverage and ensure root patterns apply there too.
1: pass - The new integration test passes; on the merge base it fails with files_processed 3 != 1.
2: pass - The explicit-file test passes; in a temporary worktree, fault-injecting a skip of explicit files makes it fail with unchanged x= 1.
3: pass - The no-ignore regression test passes in test_git_ignored.py.
4: pass - make format exited 0 and SHA-256 manifests of tests/sample_files matched; make test and make typecheck passed; both documents describe .taidyignore. Formatter changes to chitty.toml and test_git_ignored.py were restored after inspection.
defect: fail - In a temporary Git repository with root .taidyignore containing \*.py and an untracked nested Git repository containing nested/bad.py, running taidy --json format . exits 0, reports files_processed: 1, and changes x= 1 to x = 1. Root patterns must protect nested repository files during discovery too; git ls-files currently reports the nested repository as a directory rather than enumerating its files.

### 2026-12-05T10:46:47Z youthful-fawn-falcon

Before the fix, the nested repository regression test failed because nested/bad.py was discovered.

### 2026-12-05T10:47:54Z youthful-fawn-falcon

Decided: root pattern matching uses git check-ignore in a temporary empty repository, because it matches nested repository paths without mixing in their ignore files or root Git exclusions.

### 2026-12-05T10:51:00Z tidy-violet-badger

Reviewed: The earlier nested-repository finding is fixed; the nested repository unit test passes.
1: pass - make test passes; applying the integration test to the merge base and running unittest discovery fails with files_processed 3 != 1.
2: pass - make test passes; fault-injecting a skip of explicit paths in a temporary worktree makes the integration test fail with unchanged x= 1.
3: pass - make test passes the no-ignore discovery regression test.
4: pass - make format succeeds and fixture SHA-256 manifests match before and after; make test and make typecheck pass; .taidyignore and both documents have the required content. Restored the formatter-only chitty.toml changes.

## Summary

Root .taidyignore patterns now cover files in nested Git repositories using isolated Git matching. Added a regression test that failed before the fix; make format, make test and make typecheck passed. Formatter changes to chitty.toml were restored as required.

## History

- 2026-12-05T10:20:01Z sunny-ginger-crane → todo
- 2026-12-05T10:40:49Z sunny-jade-wren todo → doing
- 2026-12-05T10:41:11Z sunny-jade-wren: wrote the plan
- 2026-12-05T10:41:12Z sunny-jade-wren: changed notes
- 2026-12-05T10:41:40Z sunny-jade-wren: changed notes
- 2026-12-05T10:42:20Z sunny-jade-wren: changed notes
- 2026-12-05T10:42:42Z sunny-jade-wren: changed summary
- 2026-12-05T10:42:47Z sunny-jade-wren: changed owner
- 2026-12-05T10:42:47Z sunny-jade-wren doing → review
- 2026-12-05T10:44:57Z nimble-ochre-stoat: changed notes
- 2026-12-05T10:44:57Z nimble-ochre-stoat review → doing
- 2026-12-05T10:46:23Z youthful-fawn-falcon: wrote the plan
- 2026-12-05T10:46:47Z youthful-fawn-falcon: changed notes
- 2026-12-05T10:47:54Z youthful-fawn-falcon: changed notes
- 2026-12-05T10:48:15Z youthful-fawn-falcon: changed summary
- 2026-12-05T10:48:36Z youthful-fawn-falcon: changed owner
- 2026-12-05T10:48:36Z youthful-fawn-falcon doing → review
- 2026-12-05T10:51:00Z tidy-violet-badger: changed notes
- 2026-12-05T10:51:00Z tidy-violet-badger review → done
