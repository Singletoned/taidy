---
title: Honor `.prettierignore` when invoking Prettier
status: done
labels:
  - formatting
priority: high
depends_on:
  - TASK-21
created: 2026-11-13
---

## Description

Prettier 3 reads `.gitignore` and `.prettierignore` from its current directory only, and it honours them even for files named explicitly (checked with Prettier 3.7.4: `prettier --check sub/bad.md` with `sub/` in `./.prettierignore` exits 0). Taidy runs Prettier in its own current directory, so from a project root `.prettierignore` already works. Run from a subdirectory, the root ignore files are not found and ignored files are checked and rewritten. That is how a project listing `chitty/` in `.prettierignore` (the `TASK-23` case: Prettier rewriting pasted output in ticket files) would still be rewritten by `cd sub && taidy .`.

### Design

- The project root is the Git root of the current directory (`find_git_root(Path.cwd())` in `taidy/cli.py`), or the current directory when it is not in a Git repository.
- Add a pure function `prettier_ignore_args(root: Path) -> list[str]` returning `["--ignore-path", str(root / ".gitignore"), "--ignore-path", str(root / ".prettierignore")]`. Prettier resolves patterns in an ignore file relative to that file, and a missing ignore file is not an error (both checked with Prettier 3.7.4). Passing both keeps Prettier's default of reading both files.
- Every Prettier `--check` and `--write` command in `LINTER_MAP` and `FORMATTER_MAP` adds those arguments after its other options and before the files, computing the root when the command is built. The `.pug` command is out of scope (`TASK-1` reworks it).
- Document in `README.md`: Prettier uses the project root's `.gitignore` and `.prettierignore`, even for files named explicitly, and a project can list paths such as `chitty/` in `.prettierignore` to keep Prettier off them. Files named from outside that project still use the current project root's ignore files.

No property test: `prettier_ignore_args` has a single input and a fixed output shape, and the root lookup is the existing `find_git_root`. Example tests cover a Git root, a subdirectory and a non-Git directory.

Out of scope: a new ignore language; applying `.prettierignore` to other tools; changing taidy's own file discovery; the `.pug` command.

## Acceptance Criteria

- [x] A unit test in `tests/unit/test_adapter_inventory.py` iterates every candidate in `LINTER_MAP` and `FORMATTER_MAP` except the `.pug` selector (whose command installs npm packages), calls `command(["a.md"])`, ignores results whose tool is not `prettier`, and for each Prettier one checks three working directories: a temporary root containing a `.git` directory, its subdirectory `x/y`, and a temporary directory with `taidy.cli.find_git_root` patched to return `None`. It asserts the arguments contain `prettier_ignore_args(<expected root>)` as one contiguous run immediately before `a.md`, where the expected root is the resolved temporary root in the first two cases and the resolved current directory in the third. It also asserts the `.md` check, `.md` write, `.yml` lint and `.github-workflow` lint candidates were among those checked, so it cannot pass with no Prettier candidates. It fails on today's code.
- [x] A Docker test in `tests/docker_tests/test_markdown.py` builds the `node18` environment with `build_environment` and creates a workspace with an empty `.git` directory, a `.prettierignore` containing `sub/`, and `sub/bad.md` holding `# T` and `- a` with no blank line between them. It runs `docker run --rm -v <workspace>:/tmp/workdir -w /tmp/workdir/sub <tag> python3 -m taidy lint bad.md` and asserts exit 0, then runs `format bad.md` the same way and asserts the file bytes are unchanged. As a control, with `.prettierignore` removed, `lint bad.md` from `sub` exits non-zero. The lint and format assertions fail on today's code, and the review note quotes `make test-docker` passing.
- [x] `make test`, `make typecheck` and `make check` pass, and `README.md` documents the root and ignore-file rule described above.

## Plan

Independently demonstrate the Docker format regression against the original implementation, restore the fix, and rerun required checks before review.

## Notes

The suggested implementation must first run the new regression test against the current implementation and record that it fails.

Merged from `TASK-23` (echonomicon suggestion): `prettier` strips leading indentation from unfenced pasted output in `chitty/tasks/*.md`, so every `mate check` rewrites other agents' tickets. Honouring `.prettierignore` lets a project list `chitty/`; document that use. Skipping `chitty/` by default was rejected as tool-specific. Also check whether `prettier` already skips explicitly passed files listed in `.prettierignore`.

The initial inventory regression test fails against the original implementation: ignore arguments are absent. The non-Git case and Docker regression remain to be added.

Implemented ignore arguments and initial inventory regression passes. Existing bunx expectation now fails and must be updated; non-Git and Docker regression tests, documentation and full verification remain.

Docker regression fails on the original implementation: lint returns 1 instead of 0. The fixed implementation passes the test.

Review failed (tests): The Docker regression stops at the first failing lint assertion on the original implementation, so it does not establish the required independent format regression. Run the format assertion independently against the original implementation and record its failure.
1: pass - Inventory regression reported failing on the original implementation; `make test` reports `test_prettier_ignore_paths ... ok`.
2: fail - `make test-docker` reports `Ran 30 tests ... OK`; the earlier worker note records only the original lint failure, and the test aborts before the format assertion. Evidence that format fails without the fix is missing.
3: pass - `make test`, `make typecheck`, and `make check` exited 0; README documents the specified root and ignore rules. Typecheck emitted a warning that mypy no longer supports Python 3.8.

Independently ran Docker format against c1987f4^ taidy/cli.py with the specified ignored workspace: format exited 0 but changed bytes from b"# T\\n- a\\n" to b"# T\\n\\n- a\\n"; the unchanged-bytes assertion failed. Restored the implementation afterward.

Reviewed: The previous missing independent format evidence is resolved by the worker regression note.
1: pass - `make test` reports `test_prettier_ignore_paths ... ok`; the worker recorded that the original implementation lacked ignore arguments and failed the regression.
2: pass - `make test-docker` reports `Ran 30 tests` and `OK`; the worker recorded original lint exit 1 and independent format changing bytes from `# T\n- a\n` to `# T\n\n- a\n`.
3: pass - `make test`, `make typecheck`, and `make check` exit 0; README documents both root ignore files, explicit and outside paths, and `chitty/`. Mypy warns Python 3.8 is unsupported.

## Summary

Prettier uses project-root ignore files. Verified independent Docker lint and format regressions fail without the fix; make test, make typecheck, make check and make test-docker pass. Mypy warns that Python 3.8 is no longer supported. No follow-ups.

## History

- 2026-11-13T17:50:38Z tidy-navy-dormouse → backlog
- 2026-11-22T11:05:53Z jolly-maroon-jay: changed notes
- 2026-11-22T13:29:17Z jolly-maroon-jay: changed dependencies, description, acceptance criteria
- 2026-11-22T13:29:17Z jolly-maroon-jay backlog → planning
- 2026-11-22T13:29:32Z jolly-maroon-jay planning → cold-read
- 2026-11-22T13:30:31Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T13:30:31Z jolly-maroon-jay cold-read → planning
- 2026-11-22T13:30:31Z jolly-maroon-jay planning → todo
- 2026-11-22T16:30:47Z friendly-umber-ibis todo → doing
- 2026-11-22T16:31:00Z friendly-umber-ibis: wrote the plan
- 2026-11-22T16:33:27Z friendly-umber-ibis: changed notes
- 2026-11-22T16:34:05Z friendly-umber-ibis: changed notes
- 2026-11-22T16:35:15Z friendly-umber-ibis: changed notes
- 2026-11-22T16:36:38Z friendly-umber-ibis: changed summary
- 2026-11-22T16:36:41Z friendly-umber-ibis doing → review
- 2026-11-22T16:39:01Z golden-pearl-vole: changed acceptance criteria, notes
- 2026-11-22T16:39:01Z golden-pearl-vole review → doing
- 2026-11-22T16:40:11Z tidy-ebony-quail: wrote the plan
- 2026-11-22T16:40:30Z tidy-ebony-quail: changed notes
- 2026-11-22T16:41:43Z tidy-ebony-quail: changed summary
- 2026-11-22T16:41:44Z tidy-ebony-quail doing → review
- 2026-11-22T16:43:36Z plucky-coral-marten: changed notes; ticked acceptance criteria
- 2026-11-22T16:43:36Z plucky-coral-marten review → done
