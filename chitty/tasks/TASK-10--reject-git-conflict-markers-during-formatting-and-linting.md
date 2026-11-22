---
title: Reject Git conflict markers during formatting and linting
status: doing
labels:
  - reliability
priority: high
depends_on:
  - TASK-21
created: 2026-11-13
---

## Description

Taidy formats and lints files that still contain Git conflict markers, so a leftover `<<<<<<< HEAD` line can be committed with every check passing (seen in Chitty, `defcbf3`). Add a conflict-marker check that runs before any tool and fails loudly.

### Rule

A line is a conflict marker when, after removing one trailing `\r`, it is exactly `<<<<<<<`, `|||||||` or `>>>>>>>`, or starts with one of them followed by a space. Lines of `=======` are never reported: they are valid Markdown setext heading underlines, and the three markers above are enough to catch a leftover conflict. Near misses are not markers: six or eight repeated characters, a marker preceded by whitespace, or a marker followed directly by a non-space character (`<<<<<<<x`).

### Design

- Add a pure function `find_conflict_marker_lines(content: bytes) -> list[int]` in `taidy/cli.py`, returning the 1-based line numbers of marker lines in order. It works on bytes so a file that is not valid UTF-8 never crashes it. Keep the markers in a module-level constant.
- In `process_files` (`taidy/cli.py`, `def process_files`), right after directories are expanded into `expanded_files` and before files are grouped by selector, read every file in `expanded_files` with `Path(file).read_bytes()` (not `open()`, so existing tests that patch `taidy.cli.Path.read_bytes` keep working) and run the function. This includes files that have no adapter, such as an explicitly named `notes.flibble`. Skip the check when `dry_run` is true; dry runs only list commands.
- When there is at least one finding: run no formatter or linter for any file, print each finding to stderr as `<file>:<line>: conflict marker` (the file as it appears in `expanded_files`), and return a `ProcessingResult` with `exit_code=1`, `files_processed=0`, `tools_used=[]`, `not_checked=[]`, and `errors` holding exactly those finding strings. Print them with `print(..., file=sys.stderr)`, not the logger: the logger writes to stdout, which would break `--json`, and `--quiet` must not hide them.
- When there are no findings, behaviour is unchanged.
- Do not catch `OSError` from reading a file; vanishing files are `TASK-12`. Existing unit tests that call `process_files` on paths that do not exist, with `os.path.exists` patched, would now raise `FileNotFoundError`: patch `taidy.cli.Path.read_bytes` in them (for example `new=lambda _: b""`, as other tests already do). Known cases: `test_unknown_file_is_not_checked_without_failure` and `test_recognized_file_without_tools_is_not_checked_without_failure` in `tests/unit/test_linter_execution.py`, and `test_security_selector_dispatches_for_a_single_directory` in `tests/unit/test_adapter_inventory.py` (the selector-dispatch test there is already patched); run `make test` to find any others.
- `make check` runs `taidy lint .` on this repository, so no line in the new tests, the README or the ticket files may start with a marker. Build marker lines in tests by concatenation, for example `"<" * 7 + " HEAD"`.
- Add a short README note that taidy refuses to run on files with conflict markers.

### Property testing

The repository has no property-testing tool. Add Hypothesis: put `hypothesis` in `[dependency-groups] dev` in `pyproject.toml` and run `uv lock`, so `uv sync` (the configured setup) installs it. Tests stay `unittest` classes using `hypothesis.given`. With `@given`, create mocks with `with patch(...)` and temporary directories inside the test body, not with decorators or `setUp`: decorator mocks keep call counts across examples, and `setUp` state trips the function-scoped fixture health check. Draw `Mode` with `sampled_from(Mode)`, and pass files to `process_files` in generated order.

First add `find_conflict_marker_lines` raising `NotImplementedError`, so the new tests fail on behaviour rather than at import, and record in a note that they fail.

Out of scope: resolving or rewriting markers; files taidy did not select; changing formatter behaviour; disappearing files (`TASK-12`).

## Acceptance Criteria

- [ ] A Hypothesis property test in `tests/unit/test_conflict_markers.py` generates documents as lists of lines, each either a marker line (one of the three markers, alone or followed by a space and arbitrary text) or a non-marker line: text drawn from an alphabet without `<`, `|`, `>`, `\n` and `\r`, or one of the near misses (`=======`, `======= x`, six and eight repeated marker characters, a marker after a space or tab, a marker followed by a non-space character). Each line ends with a separately drawn `\n` or `\r\n`, and the final line may have none. It asserts `find_conflict_marker_lines` returns exactly the 1-based positions of the marker lines; a second property asserts any `bytes` input returns a list without raising. Both fail with the `NotImplementedError` stub.
- [ ] A Hypothesis property test calls `process_files` in each `Mode` on 1 to 5 generated files in a temporary directory, each with a `.py` or `.flibble` suffix and each with or without marker lines at generated positions among non-marker lines from the criterion 1 generator, with `taidy.cli.is_command_available` patched to return true and `taidy.cli.execute_batched_command` patched to return 0. When any file has a marker it asserts the patched command was never called, `exit_code` is 1, and `errors` equals the list of `<file>:<line>: conflict marker` strings for every marker, in file then line order; otherwise it asserts `errors` is empty and, when any `.py` file was given, the command was called.
- [ ] An integration test in `tests/integration/test_conflict_markers.py` runs `python -m taidy lint` in a subprocess: on a `.py` file with a `<<<<<<< HEAD` line (built by concatenation) on line 3 it exits 1 with `<file>:3: conflict marker` in stderr; on an explicitly named `notes.flibble` with a marker it reports that file too; with `--json` stdout still parses as JSON whose `errors` lists the finding. A Markdown file with a `=======` setext heading underline and no markers is a guard against reporting `=======` (it passes today; the failing-first coverage is the `=======` near miss in criterion 1): under `--json`, `errors` holds no `conflict marker` entry and stderr does not name the file.
- [ ] Example tests in `tests/unit/test_conflict_markers.py`: `process_files` with `dry_run=True` and `is_command_available` patched to true, on a `.py` file containing a marker, returns exit code 0 and prints no finding to stderr (a guard against checking during dry runs; it passes today); and `process_files` on a directory containing `sub/a.py` with a marker on line 2 (tools patched as in criterion 2) reports exactly the path `discover_files_in_directory` returns for that file, followed by `:2: conflict marker`. The directory test fails with the stub.

## Notes

The suggested implementation must first run the new regression test against the current implementation and record that it fails.

Merged from `TASK-20` (Chitty suggestion): a merge in Chitty committed a lone `<<<<<<< HEAD` line to `README.md` (`defcbf3`) and formatting and linting passed. Chitty `main` has no setext `=======` underline, and Chitty is adding the same check to its own `make check` (its `TASK-205`).

Decision 2026-11-22 (maintainer): ignore `=======` lines entirely.

## History

- 2026-11-13T17:50:38Z tidy-navy-dormouse → backlog
- 2026-11-22T11:05:52Z jolly-maroon-jay: changed notes
- 2026-11-22T12:48:45Z jolly-maroon-jay: changed description, acceptance criteria, notes
- 2026-11-22T13:23:07Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T13:23:07Z jolly-maroon-jay backlog → planning
- 2026-11-22T13:23:15Z jolly-maroon-jay planning → cold-read
- 2026-11-22T13:24:44Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T13:25:44Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T13:25:44Z jolly-maroon-jay cold-read → planning
- 2026-11-22T13:25:45Z jolly-maroon-jay planning → todo
- 2026-11-22T13:25:54Z jolly-maroon-jay: changed dependencies
- 2026-11-22T16:19:50Z lively-umber-urchin todo → doing
