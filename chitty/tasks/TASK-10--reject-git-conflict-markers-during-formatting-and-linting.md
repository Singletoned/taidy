---
title: Reject Git conflict markers during formatting and linting
status: done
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

A line is a run of bytes ending at `\n` (a lone `\r` does not end a line). It is a conflict marker when, after removing exactly one trailing `\r`, it is exactly `<<<<<<<`, `|||||||` or `>>>>>>>`, or starts with one of them followed by a space. Lines of `=======` are never reported: they are valid Markdown setext heading underlines, and the three markers above are enough to catch a leftover conflict. Near misses are not markers: six or eight repeated characters, a marker preceded by whitespace, or a marker followed directly by a non-space character (`<<<<<<<x`, or a tab after the marker).

### Design

- Add a pure function `find_conflict_marker_lines(content: bytes) -> list[int]` in `taidy/cli.py`, returning the 1-based line numbers of marker lines in order. It works on bytes so a file that is not valid UTF-8 never crashes it. Keep the markers in a module-level constant.
- In `process_files` (`taidy/cli.py`, `def process_files`), right after directories are expanded into `expanded_files` and before files are grouped by selector, read every file in `expanded_files` with `Path(file).read_bytes()` (not `open()`, so existing tests that patch `taidy.cli.Path.read_bytes` keep working) and run the function. This includes files that have no adapter, such as an explicitly named `notes.flibble`. Skip the check when `dry_run` is true; dry runs only list commands.
- When there is at least one finding: run no formatter or linter for any file, print each finding to stderr as `<file>:<line>: conflict marker` (the file as it appears in `expanded_files`), and return a `ProcessingResult` with `exit_code=1`, `files_processed=0`, `tools_used=[]`, `not_checked=[]`, `unavailable=[]`, and `errors` holding exactly those finding strings. Print them with `print(..., file=sys.stderr)`, not the logger: the logger writes to stdout, which would break `--json`, and `--quiet` must not hide them.
- When there are no findings, behaviour is unchanged.
- Do not catch `OSError` from reading a file; vanishing files are `TASK-12`. Existing unit tests that call `process_files` on paths that do not exist, with `os.path.exists` patched, would now raise `FileNotFoundError`: patch `taidy.cli.Path.read_bytes` in them (for example `new=lambda _: b""`, as other tests already do). Known cases: `test_unknown_file_is_not_checked_without_failure` and `test_recognized_file_without_tools_is_not_checked_without_failure` in `tests/unit/test_linter_execution.py`, and `test_security_selector_dispatches_for_a_single_directory` in `tests/unit/test_adapter_inventory.py` (the selector-dispatch test there is already patched); run `make test` to find any others.
- `make check` runs `taidy lint .` on this repository, so no line in the new tests, the README or the ticket files may start with a marker. Build marker lines in tests by concatenation, for example `"<" * 7 + " HEAD"`.
- Add a short README note that taidy refuses to run on files with conflict markers.

### Property testing

Hypothesis is already a dev dependency (`pyproject.toml` `[dependency-groups] dev`, used by `tests/unit/test_global_flags.py`); use it. Tests stay `unittest` classes using `hypothesis.given`. With `@given`, create mocks with `with patch(...)` and temporary directories inside the test body, not with decorators or `setUp`: decorator mocks keep call counts across examples, and `setUp` state trips the function-scoped fixture health check. Draw `Mode` with `sampled_from(Mode)`, and pass files to `process_files` in generated order.

First add `find_conflict_marker_lines` raising `NotImplementedError`, so the new tests fail on behaviour rather than at import, and record in a note that they fail.

Out of scope: resolving or rewriting markers; files taidy did not select; changing formatter behaviour; disappearing files (`TASK-12`).

## Acceptance Criteria

- [ ] A Hypothesis property test in `tests/unit/test_conflict_markers.py` generates documents as lists of lines, each either a marker line (one of the three markers, alone or followed by a space and arbitrary text) or a non-marker line: text drawn from an alphabet without `<`, `|`, `>`, `\n` and `\r`, or one of the near misses (`=======`, `======= x`, six and eight repeated marker characters, a marker after a space or tab, a marker followed by a non-space character, such as `x` or a tab, a marker followed by `\r\r`, and `x\r` followed by a marker on the same `\n`-terminated line). Each line ends with a separately drawn `\n` or `\r\n`, and the final line may have none. It asserts `find_conflict_marker_lines` returns exactly the 1-based positions of the marker lines; a second property asserts any `bytes` input returns a list without raising. Both fail with the `NotImplementedError` stub.
- [ ] A Hypothesis property test calls `process_files` in each `Mode` on 1 to 5 generated files in a temporary directory, each with a `.py` or `.flibble` suffix and each with or without marker lines at generated positions among non-marker lines from the criterion 1 generator, with `taidy.cli.is_command_available` patched to return true and `taidy.cli.execute_batched_command` patched to return 0. When any file has a marker it asserts the patched command was never called, `exit_code` is 1, and `errors` equals the list of `<file>:<line>: conflict marker` strings for every marker, in file then line order; otherwise it asserts `errors` is empty and, when any `.py` file was given, the command was called.
- [ ] An integration test in `tests/integration/test_conflict_markers.py` runs `python -m taidy lint` in a subprocess: on a `.py` file with a `<<<<<<< HEAD` line (built by concatenation) on line 3 it exits 1 with `<file>:3: conflict marker` in stderr; on an explicitly named `notes.flibble` with a marker it reports that file too; with `--json` stdout still parses as JSON whose `errors` lists the finding. A Markdown file with a `=======` setext heading underline and no markers is a guard against reporting `=======` (it passes today; the failing-first coverage is the `=======` near miss in criterion 1): under `--json`, `errors` holds no `conflict marker` entry and stderr has no `<file>:2: conflict marker` line. Other tools may still name the file in stderr (Prettier warns that it would rewrite the setext heading); that is not a failure.
- [ ] Example tests in `tests/unit/test_conflict_markers.py`: `process_files` with `dry_run=True` and `is_command_available` patched to true, on a `.py` file containing a marker, returns exit code 0 and prints no finding to stderr (a guard against checking during dry runs; it passes today); and `process_files` on a directory containing `sub/a.py` with a marker on line 2 (tools patched as in criterion 2) reports exactly the path `discover_files_in_directory` returns for that file, followed by `:2: conflict marker`. The directory test fails with the stub.

## Plan

Add tab and carriage-return near misses, run regression tests, correct the detector, and verify and hand off.

## Notes

The suggested implementation must first run the new regression test against the current implementation and record that it fails.

Merged from `TASK-20` (Chitty suggestion): a merge in Chitty committed a lone `<<<<<<< HEAD` line to `README.md` (`defcbf3`) and formatting and linting passed. Chitty `main` has no setext `=======` underline, and Chitty is adding the same check to its own `make check` (its `TASK-205`).

Decision 2026-11-22 (maintainer): ignore `=======` lines entirely.

Both initial Hypothesis properties fail with NotImplementedError using `uv run python -m unittest tests.unit.test_conflict_markers`, as required.

With the preflight temporarily removed, the directory regression and subprocess integration test both failed; restoring it makes them exercise the new behavior.

Review failed (tests): Newly discovered coverage gap: generate arbitrary marker suffix text, including marker characters, rather than reusing the restricted non-marker alphabet.
1: fail - `tests/unit/test_conflict_markers.py` uses `SAFE_TEXT` for marker suffixes, excluding `<`, `|`, and `>` contrary to the arbitrary-text requirement. The worker recorded both properties failing with the stub; `make test` passes now.
2: pass - `make test` passes; running `test_preflight` with `find_conflict_marker_lines` patched to return an empty list fails with `[] != [finding]`.
3: pass - `make test` passes the subprocess test; the worker recorded the integration test failing with preflight removed.
4: pass - `make test` passes both examples; the worker recorded the directory test failing with preflight removed. `make typecheck` reports success.

The expanded marker-suffix property and arbitrary-bytes property both fail against a NotImplementedError stub.

Runner error (check): check exited with status 2:

```text
uv run python -m unittest discover tests/unit -v
test_command_fallback_order_matches_inventory (test_adapter_inventory.TestAdapterInventory.test_command_fallback_order_matches_inventory) ... ok
test_every_non_security_selector_dispatches_to_its_first_candidate (test_adapter_inventory.TestAdapterInventory.test_every_non_security_selector_dispatches_to_its_first_candidate) ... ok
test_github_workflow_lint_runs_plain_actionlint (test_adapter_inventory.TestAdapterInventory.test_github_workflow_lint_runs_plain_actionlint)
actionlint has no `-quiet` flag, so it must receive only the files. ... ok
test_inventory_covers_every_configured_selector (test_adapter_inventory.TestAdapterInventory.test_inventory_covers_every_configured_selector) ... ok
test_manifest_covers_command_maps_and_drives_adapter_policy (test_adapter_inventory.TestAdapterInventory.test_manifest_covers_command_maps_and_drives_adapter_policy) ... ok
test_prettier_prefers_path_then_uses_bunx (test_adapter_inventory.TestAdapterInventory.test_prettier_prefers_path_then_uses_bunx) ... ok
test_python_prefers_path_then_uses_uvx (test_adapter_inventory.TestAdapterInventory.test_python_prefers_path_then_uses_uvx) ... ok
test_security_selector_dispatches_for_a_single_directory (test_adapter_inventory.TestAdapterInventory.test_security_selector_dispatches_for_a_single_directory) ... ok
test_suggestions_derive_from_manifest (test_adapter_inventory.TestAdapterInventory.test_suggestions_derive_from_manifest) ... ok
test_arbitrary_bytes (test_conflict_markers.ConflictMarkerTests.test_arbitrary_bytes) ... ok
test_directory (test_conflict_markers.ConflictMarkerTests.test_directory) ... ERROR
test_dry_run (test_conflict_markers.ConflictMarkerTests.test_dry_run) ... ok
test_marker_positions (test_conflict_markers.ConflictMarkerTests.test_marker_positions) ... ok
test_preflight (test_conflict_markers.ConflictMarkerTests.test_preflight) ... ERROR
test_execute_batched_command_deduplication (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_deduplication)
Test file deduplication in batched commands. ... ok
test_execute_batched_command_exception (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_exception)
Test general exception handling. ... ok
test_execute_batched_command_failure (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_failure)
Test failed batched command execution. ... Error message
ok
test_execute_batched_command_just_fmt_special (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_just_fmt_special)
Test special handling for 'just --fmt' command. ... ok
test_execute_batched_command_not_found (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_not_found)
Test command not found scenario. ... ok
test_execute_batched_command_success (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_success)
Test successful batched command execution. ... Dry run - commands that would be executed:
lint:
  ruff check --quiet /var/folders/k6/f9sc719s7796fqb92smsvq0r0000gn/T/tmpi_qbqv2x/a.py
Command output
ok
test_execute_batched_command_taplo_environment (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_taplo_environment)
Test special environment variable for taplo command. ... ok
test_execute_batched_command_trufflehog_git_special (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_trufflehog_git_special)
Test special handling for 'trufflehog git' command. ... ok
test_execute_batched_command_trufflehog_quiet_on_success (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_trufflehog_quiet_on_success)
Trufflehog should be quiet on clean scans by default. ... ok
test_execute_batched_command_trufflehog_strips_banner_on_findings (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_trufflehog_strips_banner_on_findings)
Trufflehog banner should be removed while keeping findings. ... ok
test_default_mode_formats_before_linting (test_linter_execution.TestProcessFilesOrchestration.test_default_mode_formats_before_linting)
Default mode should not run formatter and linter batches concurrently. ... ok
test_default_mode_stops_if_formatting_still_fails (test_linter_execution.TestProcessFilesOrchestration.test_default_mode_stops_if_formatting_still_fails)
Linting should not run after a formatter fails its settling rerun. ... ok
test_default_output_summarizes_unavailable_groups_once (test_linter_execution.TestProcessFilesOrchestration.test_default_output_summarizes_unavailable_groups_once) ... ok
test_directory_tools_receive_only_discovered_files (test_linter_execution.TestProcessFilesOrchestration.test_directory_tools_receive_only_discovered_files)
Formatter traversal must not escape Taidy's discovery policy. ... ok
test_failed_command_is_rerun_before_reporting_failure (test_linter_execution.TestProcessFilesOrchestration.test_failed_command_is_rerun_before_reporting_failure)
Fix-capable tools should get one settling rerun before taidy fails. ... ok
test_formatting_fails_when_files_do_not_stabilize (test_linter_execution.TestProcessFilesOrchestration.test_formatting_fails_when_files_do_not_stabilize)
An endlessly changing file is reported as an infrastructure failure. ... ok
test_formatting_retries_changed_files_until_stable (test_linter_execution.TestProcessFilesOrchestration.test_formatting_retries_changed_files_until_stable)
Formatters rerun files changed by a successful formatting pass. ... ok
test_linter_findings_remain_nonzero (test_linter_execution.TestProcessFilesOrchestration.test_linter_findings_remain_nonzero) ... ok
test_recognized_file_without_tools_is_not_checked_without_failure (test_linter_execution.TestProcessFilesOrchestration.test_recognized_file_without_tools_is_not_checked_without_failure)
Recognized files remain successful best-effort outcomes when tools are absent. ... No available tool for .py lint, format; files were not checked
ok
test_suggest_command_dispatches_without_processing_paths (test_linter_execution.TestProcessFilesOrchestration.test_suggest_command_dispatches_without_processing_paths) ... ok
test_symbolic_link_input_is_skipped (test_linter_execution.TestProcessFilesOrchestration.test_symbolic_link_input_is_skipped)
A symlink input must not cause Taidy to edit or lint its target. ... Path linked.py is a symbolic link, skipping
ok
test_unknown_file_is_not_checked_without_failure (test_linter_execution.TestProcessFilesOrchestration.test_unknown_file_is_not_checked_without_failure)
Unsupported inputs are reported, rather than treated as tool failures. ... No adapter configured for extension .flibble in both mode. This file was not checked.
ok
test_trufflehog_git_uses_encoded_uri (test_linter_execution.TestTrufflehogCommand.test_trufflehog_git_uses_encoded_uri)
Git mode should use a properly encoded file URI even with spaces. ... ok
test_trufflehog_quiet_log_level_by_default (test_linter_execution.TestTrufflehogCommand.test_trufflehog_quiet_log_level_by_default)
Default runs should use quiet trufflehog logging. ... ok
test_trufflehog_respects_verbose_logging (test_linter_execution.TestTrufflehogCommand.test_trufflehog_respects_verbose_logging)
Verbose runs should allow more chatty trufflehog logs. ... ok

======================================================================
ERROR: test_directory (test_conflict_markers.ConflictMarkerTests.test_directory)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/test_conflict_markers.py", line 101, in test_directory
    result = process_files([directory], Mode.LINT)
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/../../taidy/cli.py", line 1493, in process_files
    return ProcessingResult(0, 1, [], findings, [])
TypeError: ProcessingResult.__init__() missing 1 required positional argument: 'unavailable'

======================================================================
ERROR: test_preflight (test_conflict_markers.ConflictMarkerTests.test_preflight)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/test_conflict_markers.py", line 50, in test_preflight
    st.lists(
           ^^
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/.venv/lib/python3.13/site-packages/hypothesis/core.py", line 2334, in wrapped_test
    raise the_error_hypothesis_found
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/test_conflict_markers.py", line 76, in test_preflight
    result = process_files(paths, mode)
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/../../taidy/cli.py", line 1493, in process_files
    return ProcessingResult(0, 1, [], findings, [])
TypeError: ProcessingResult.__init__() missing 1 required positional argument: 'unavailable'
Failing test case: test_preflight(
    # The test always failed when commented parts were varied together.
    self=<test_conflict_markers.ConflictMarkerTests testMethod=test_preflight>,
    files=[(
         '.py',  # or any other generated value
         [(
              True,
              '<<<<<<<',  # or any other generated value
          )],
     )],
    mode=Mode.BOTH,  # or any other generated value
)
Explanation:
    These lines were always and only run by failing test cases:
        /Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/../../taidy/cli.py:1445
        /Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/../../taidy/cli.py:1491
        /Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/test_conflict_markers.py:28

----------------------------------------------------------------------
Ran 39 tests in 0.315s

FAILED (errors=2)
make: *** [test-unit] Error 1

```

Worktree: `/Users/singletoned/src/singletoned/taidy/.worktrees/task-10`

Error output:

````text
check exited with status 2:
```text
uv run python -m unittest discover tests/unit -v
test_command_fallback_order_matches_inventory (test_adapter_inventory.TestAdapterInventory.test_command_fallback_order_matches_inventory) ... ok
test_every_non_security_selector_dispatches_to_its_first_candidate (test_adapter_inventory.TestAdapterInventory.test_every_non_security_selector_dispatches_to_its_first_candidate) ... ok
test_github_workflow_lint_runs_plain_actionlint (test_adapter_inventory.TestAdapterInventory.test_github_workflow_lint_runs_plain_actionlint)
actionlint has no `-quiet` flag, so it must receive only the files. ... ok
test_inventory_covers_every_configured_selector (test_adapter_inventory.TestAdapterInventory.test_inventory_covers_every_configured_selector) ... ok
test_manifest_covers_command_maps_and_drives_adapter_policy (test_adapter_inventory.TestAdapterInventory.test_manifest_covers_command_maps_and_drives_adapter_policy) ... ok
test_prettier_prefers_path_then_uses_bunx (test_adapter_inventory.TestAdapterInventory.test_prettier_prefers_path_then_uses_bunx) ... ok
test_python_prefers_path_then_uses_uvx (test_adapter_inventory.TestAdapterInventory.test_python_prefers_path_then_uses_uvx) ... ok
test_security_selector_dispatches_for_a_single_directory (test_adapter_inventory.TestAdapterInventory.test_security_selector_dispatches_for_a_single_directory) ... ok
test_suggestions_derive_from_manifest (test_adapter_inventory.TestAdapterInventory.test_suggestions_derive_from_manifest) ... ok
test_arbitrary_bytes (test_conflict_markers.ConflictMarkerTests.test_arbitrary_bytes) ... ok
test_directory (test_conflict_markers.ConflictMarkerTests.test_directory) ... ERROR
test_dry_run (test_conflict_markers.ConflictMarkerTests.test_dry_run) ... ok
test_marker_positions (test_conflict_markers.ConflictMarkerTests.test_marker_positions) ... ok
test_preflight (test_conflict_markers.ConflictMarkerTests.test_preflight) ... ERROR
test_execute_batched_command_deduplication (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_deduplication)
Test file deduplication in batched commands. ... ok
test_execute_batched_command_exception (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_exception)
Test general exception handling. ... ok
test_execute_batched_command_failure (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_failure)
Test failed batched command execution. ... Error message
ok
test_execute_batched_command_just_fmt_special (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_just_fmt_special)
Test special handling for 'just --fmt' command. ... ok
test_execute_batched_command_not_found (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_not_found)
Test command not found scenario. ... ok
test_execute_batched_command_success (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_success)
Test successful batched command execution. ... Dry run - commands that would be executed:
lint:
  ruff check --quiet /var/folders/k6/f9sc719s7796fqb92smsvq0r0000gn/T/tmpi_qbqv2x/a.py
Command output
ok
test_execute_batched_command_taplo_environment (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_taplo_environment)
Test special environment variable for taplo command. ... ok
test_execute_batched_command_trufflehog_git_special (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_trufflehog_git_special)
Test special handling for 'trufflehog git' command. ... ok
test_execute_batched_command_trufflehog_quiet_on_success (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_trufflehog_quiet_on_success)
Trufflehog should be quiet on clean scans by default. ... ok
test_execute_batched_command_trufflehog_strips_banner_on_findings (test_linter_execution.TestExecuteBatchedCommand.test_execute_batched_command_trufflehog_strips_banner_on_findings)
Trufflehog banner should be removed while keeping findings. ... ok
test_default_mode_formats_before_linting (test_linter_execution.TestProcessFilesOrchestration.test_default_mode_formats_before_linting)
Default mode should not run formatter and linter batches concurrently. ... ok
test_default_mode_stops_if_formatting_still_fails (test_linter_execution.TestProcessFilesOrchestration.test_default_mode_stops_if_formatting_still_fails)
Linting should not run after a formatter fails its settling rerun. ... ok
test_default_output_summarizes_unavailable_groups_once (test_linter_execution.TestProcessFilesOrchestration.test_default_output_summarizes_unavailable_groups_once) ... ok
test_directory_tools_receive_only_discovered_files (test_linter_execution.TestProcessFilesOrchestration.test_directory_tools_receive_only_discovered_files)
Formatter traversal must not escape Taidy's discovery policy. ... ok
test_failed_command_is_rerun_before_reporting_failure (test_linter_execution.TestProcessFilesOrchestration.test_failed_command_is_rerun_before_reporting_failure)
Fix-capable tools should get one settling rerun before taidy fails. ... ok
test_formatting_fails_when_files_do_not_stabilize (test_linter_execution.TestProcessFilesOrchestration.test_formatting_fails_when_files_do_not_stabilize)
An endlessly changing file is reported as an infrastructure failure. ... ok
test_formatting_retries_changed_files_until_stable (test_linter_execution.TestProcessFilesOrchestration.test_formatting_retries_changed_files_until_stable)
Formatters rerun files changed by a successful formatting pass. ... ok
test_linter_findings_remain_nonzero (test_linter_execution.TestProcessFilesOrchestration.test_linter_findings_remain_nonzero) ... ok
test_recognized_file_without_tools_is_not_checked_without_failure (test_linter_execution.TestProcessFilesOrchestration.test_recognized_file_without_tools_is_not_checked_without_failure)
Recognized files remain successful best-effort outcomes when tools are absent. ... No available tool for .py lint, format; files were not checked
ok
test_suggest_command_dispatches_without_processing_paths (test_linter_execution.TestProcessFilesOrchestration.test_suggest_command_dispatches_without_processing_paths) ... ok
test_symbolic_link_input_is_skipped (test_linter_execution.TestProcessFilesOrchestration.test_symbolic_link_input_is_skipped)
A symlink input must not cause Taidy to edit or lint its target. ... Path linked.py is a symbolic link, skipping
ok
test_unknown_file_is_not_checked_without_failure (test_linter_execution.TestProcessFilesOrchestration.test_unknown_file_is_not_checked_without_failure)
Unsupported inputs are reported, rather than treated as tool failures. ... No adapter configured for extension .flibble in both mode. This file was not checked.
ok
test_trufflehog_git_uses_encoded_uri (test_linter_execution.TestTrufflehogCommand.test_trufflehog_git_uses_encoded_uri)
Git mode should use a properly encoded file URI even with spaces. ... ok
test_trufflehog_quiet_log_level_by_default (test_linter_execution.TestTrufflehogCommand.test_trufflehog_quiet_log_level_by_default)
Default runs should use quiet trufflehog logging. ... ok
test_trufflehog_respects_verbose_logging (test_linter_execution.TestTrufflehogCommand.test_trufflehog_respects_verbose_logging)
Verbose runs should allow more chatty trufflehog logs. ... ok

======================================================================
ERROR: test_directory (test_conflict_markers.ConflictMarkerTests.test_directory)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/test_conflict_markers.py", line 101, in test_directory
    result = process_files([directory], Mode.LINT)
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/../../taidy/cli.py", line 1493, in process_files
    return ProcessingResult(0, 1, [], findings, [])
TypeError: ProcessingResult.__init__() missing 1 required positional argument: 'unavailable'

======================================================================
ERROR: test_preflight (test_conflict_markers.ConflictMarkerTests.test_preflight)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/test_conflict_markers.py", line 50, in test_preflight
    st.lists(
           ^^
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/.venv/lib/python3.13/site-packages/hypothesis/core.py", line 2334, in wrapped_test
    raise the_error_hypothesis_found
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/test_conflict_markers.py", line 76, in test_preflight
    result = process_files(paths, mode)
  File "/Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/../../taidy/cli.py", line 1493, in process_files
    return ProcessingResult(0, 1, [], findings, [])
TypeError: ProcessingResult.__init__() missing 1 required positional argument: 'unavailable'
Failing test case: test_preflight(
    # The test always failed when commented parts were varied together.
    self=<test_conflict_markers.ConflictMarkerTests testMethod=test_preflight>,
    files=[(
         '.py',  # or any other generated value
         [(
              True,
              '<<<<<<<',  # or any other generated value
          )],
     )],
    mode=Mode.BOTH,  # or any other generated value
)
Explanation:
    These lines were always and only run by failing test cases:
        /Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/../../taidy/cli.py:1445
        /Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/../../taidy/cli.py:1491
        /Users/singletoned/src/singletoned/taidy/.worktrees/task-10/tests/unit/test_conflict_markers.py:28

----------------------------------------------------------------------
Ran 39 tests in 0.315s

FAILED (errors=2)
make: *** [test-unit] Error 1

```
````

Landing failed because the branch predated `main` (39 commits behind): `ProcessingResult` gained `unavailable`, so the positional call at the conflict-marker exit raised `TypeError`; and since `TASK-29`, Prettier warns `[warn] heading.md` for the setext fixture, breaking `assertNotIn(str(markdown), stderr)`. Rebased onto `main` (backup `backup/task-10-pre-rebase`), switched the call to keyword arguments, and narrowed the assertion to `<heading.md>:2: conflict marker`. `make check` and `make typecheck` pass. Needs a fresh review.

Review failed (design): Criterion 3 contradicts unchanged behavior and the claim that the guard passes today. Prettier names the Markdown file on stderr for this fixture; the rebased test narrowed the assertion instead of meeting the criterion. Decide whether to require only absence of conflict-marker findings or change tool output behavior, which is currently out of scope.
1: pass - `make test` passed; prior worker recorded both properties failing with the stub, and the earlier suffix coverage finding was addressed.
2: pass - `make test` passed; earlier review recorded failure with detector patched to return an empty list.
3: fail - Newly discovered design contradiction: `.venv/bin/python` subprocess running `python -m taidy lint --json` on the setext fixture exited 1 and printed `[warn] .../heading.md` to stderr. The test only checks absence of a specific conflict-marker string, not absence of the filename. Decide and revise the requirement and test.
4: pass - `make test` passed; worker recorded directory regression failing with preflight removed.

Planner decision on the review above: criterion 3 requires only the absence of a conflict-marker finding for the setext file. Prettier naming the file as unformatted (since `TASK-29`) is expected. The existing narrowed assertion meets the revised criterion.

Cold read (2026-11-22) found: the design omitted the `unavailable` field (now listed); no near miss put a tab after a marker, so `rstrip` or `split` implementations would pass (criterion 1 and the rule now name the tab). The branch tests must gain the tab near miss.

Cold read 2 found: no generated line held a lone `\r`, so `splitlines()` or `rstrip(b"\r")` detectors would pass. The rule now defines a line as ending at `\n`, and criterion 1 adds the `\r\r` and `x\r<marker>` near misses.

Cold read 3 found only a stale claim (Hypothesis is already installed), now corrected. The existing branch implementation must gain the new near misses (tab, `\r\r`, `x\r` before a marker) and pass them; then hand to review.

The expanded property fails against a splitlines mutant, confirming the lone carriage-return regression coverage. The existing implementation passes without modification. Rebased onto main, retaining the latest main ticket record during task-file conflicts.

Reviewed: Previous suffix coverage and setext requirement findings are resolved.
1: pass - make check passed both properties; worker recorded both failing with NotImplementedError and the expanded property failing with a splitlines mutant.
2: pass - make check passed test_preflight; earlier review recorded failure with the detector patched to return an empty list.
3: pass - make check passed the subprocess integration test; worker recorded failure with preflight removed. The revised setext criterion checks absence of marker findings.
4: pass - make check passed dry-run and directory tests; worker recorded directory failure with preflight removed. make typecheck passed.

## Summary

Added tab and carriage-return near misses to the generated property. Existing detector passes; splitlines mutant fails. Ran chitty fix, make format, make check, and make typecheck. No follow-ups.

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
- 2026-11-22T16:20:06Z lively-umber-urchin: wrote the plan
- 2026-11-22T16:21:20Z lively-umber-urchin: changed notes
- 2026-11-22T16:22:37Z lively-umber-urchin: changed notes
- 2026-11-22T16:23:03Z lively-umber-urchin: changed summary
- 2026-11-22T16:23:04Z lively-umber-urchin doing → review
- 2026-11-22T16:24:37Z eager-white-zander: changed acceptance criteria, notes
- 2026-11-22T16:24:37Z eager-white-zander review → doing
- 2026-11-22T16:29:20Z daring-ochre-badger: wrote the plan
- 2026-11-22T16:29:31Z daring-ochre-badger: changed notes
- 2026-11-22T16:29:40Z daring-ochre-badger: changed summary
- 2026-11-22T16:29:41Z daring-ochre-badger doing → review
- 2026-11-22T16:31:29Z kind-fawn-quail: changed notes
- 2026-11-22T16:31:29Z kind-fawn-quail review → error
- 2026-11-22T22:23:24Z jolly-maroon-jay: changed owner, notes
- 2026-11-22T22:23:24Z jolly-maroon-jay error → review
- 2026-11-22T22:24:15Z sunny-amber-falcon: changed owner, acceptance criteria, notes
- 2026-11-22T22:24:15Z sunny-amber-falcon review → planning
- 2026-11-22T22:43:54Z jolly-maroon-jay: changed acceptance criteria, notes
- 2026-11-22T22:43:54Z jolly-maroon-jay planning → cold-read
- 2026-11-22T22:47:11Z jolly-maroon-jay: changed description, acceptance criteria, notes
- 2026-11-22T22:48:32Z jolly-maroon-jay: changed description, acceptance criteria, notes
- 2026-11-22T22:51:31Z jolly-maroon-jay: changed owner, description, notes
- 2026-11-22T22:51:31Z jolly-maroon-jay cold-read → todo
- 2026-11-22T22:52:22Z quick-navy-falcon todo → doing
- 2026-11-22T22:53:09Z quick-navy-falcon: wrote the plan
- 2026-11-22T22:53:35Z quick-navy-falcon: changed notes
- 2026-11-22T22:53:36Z quick-navy-falcon: changed summary
- 2026-11-22T22:53:38Z quick-navy-falcon doing → review
- 2026-11-22T22:55:00Z youthful-white-badger: changed notes
- 2026-11-22T22:55:00Z youthful-white-badger review → done
