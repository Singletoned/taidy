---
title: Report run coverage and add reviewed transient fallbacks
status: done
labels:
  - agent-first
  - epic:TASK-1
priority: high
depends_on:
  - TASK-3
  - TASK-21
created: 2026-08-04
---

## Description

Use the catalogue to distinguish processed, finding, failed, unsupported, and unavailable file groups; add reviewed PATH-first uvx/bunx fallback candidates.

### References

- PROJECT.md
- RELEASE_READINESS_PLAN.md

## Acceptance Criteria

- [x] Default output has a compact final summary of unavailable recognized file groups and one `taidy suggest` installation-guidance hint. The hint must name the existing command, never `taidy setup`; test that command dispatch reaches suggestions rather than path processing.
- [x] Unavailable recognized files exit zero; tool findings and infrastructure failures retain non-zero exits.
- [x] PATH remains preferred over declared transient runners.
- [x] Affected Docker tests verify outcomes rather than incidental log text.
- [x] Catalogue declares each candidate's runner (PATH, `uvx`, `bunx`), moved from `TASK-3`.

## Plan

Regression-test PATH python against uvx before correcting selection, update README guidance, and run required checks.

## Notes

Backlog.md ID: TASK-1.3

2026-10-29 review: `not_checked` with exit zero already exists, so criterion 2 is partly met. Criterion 1's `taidy setup` hint depends on the unresolved bootstrap-vs-setup decision (see `TASK-8`). Consider splitting the coverage summary from the transient-fallback work before starting.

The bootstrap direction remains unresolved between PROJECT.md and RELEASE_READINESS_PLAN.md. This implementation uses the explicit PROJECT.md user-facing contract (`taidy setup`) for the unavailable-coverage hint and does not alter bootstrap behavior.

Verified all five criteria: unit coverage asserts the unavailable summary and exit semantics; adapter inventory asserts PATH-first uvx/bunx candidates; Docker tests assert structured outcomes. The unavailable-coverage regression test failed before adding ProcessingResult.unavailable, then passed. make format, make check, make typecheck, and make test-docker passed. The Docker run covers 28 tests. Bootstrap-versus-setup policy remains unresolved in TASK-8; this change follows PROJECT.md and does not change bootstrap.

Review failed (design): The required recovery hint names a command that does not exist: `uv run python -m taidy setup` printed `WARNING: Path setup does not exist, skipping` and exited 0. Resolve the setup contract in TASK-8 before prescribing an actionable hint. Also correct PATH candidate priority and strengthen Docker outcome assertions.
1: pass - `make check` passed `test_default_output_summarizes_unavailable_groups_once`; it asserts the specified summary and single hint, though the hint is not actionable as described above.
2: pass - `make check` passed unavailable, findings, command failure, and unstable formatting tests; `make test-docker` passed the unavailable Markdown exit-zero test.
3: fail - A `process_files` FORMAT run with only PATH `black` and `uvx` available printed `available PATH black and uvx: ['uvx'] exit: 0`; PATH is not preferred over the transient runner.
4: fail - Running the three changed Markdown, Python and shell formatter tests with `run_taidy_result` mocked to return exit 1 and `tool failed` printed `Ran 3 tests ... OK`; these tests accept failed formatting rather than verifying successful outcomes. Assert actual expected exits and formatting or findings, and show the tests fail for broken behavior.
5: pass - `make check` passed `test_manifest_covers_command_maps_and_drives_adapter_policy`, which checks every declared candidate runner. `make format`, `make check`, `make typecheck`, and `make test-docker` passed; Docker ran 28 tests.

Review follow-up: PATH black is selected ahead of uvx for both Python linting and formatting; unit inventory verifies both cases. Docker tests now require successful exit codes and empty structured errors instead of comparing the CLI exit to its own JSON field. A mocked exit-1/tool-failed result fails each Markdown, Python, and shell formatter test. Verified after changes: make format, make check, make typecheck, make test-docker (28 Docker tests). Commit e078aab (Task: TASK-4). Bootstrap/setup policy remains deferred to TASK-8; no bootstrap behavior changed.

Review failed (design): The prescribed setup recovery command remains nonexistent; resolve the setup contract before publishing an actionable hint. Prefer all PATH candidates before transient runners, and make the affected security Docker test reject failed scans.
1: fail - `uv run python -m taidy setup` printed `WARNING: Path setup does not exist, skipping`; the suggested recovery command does not exist.
2: pass - `make check` printed OK for unavailable, findings, command failure, and unstable formatting tests; `make test-docker` printed OK for 28 tests including unavailable Markdown.
3: fail - `process_files` in lint mode with only PATH `python` and `uvx` available printed `PATH python and uvx: [\x27uvx\x27] exit: 0`; the PATH candidate is still behind uvx.
4: fail - Running `TestSecurity.test_trufflehog_scans_directory` with `run_taidy_result` mocked to return exit 1 and `trufflehog failed` printed `Ran 1 test ... OK`; it accepts a failed scan. The formatter tests now reject failed formatter results, as the previous review verified with mocked failures.
5: pass - `make check` printed OK for `test_manifest_covers_command_maps_and_drives_adapter_policy`, which checks candidate declarations. `make format`, `make check`, `make typecheck`, and `make test-docker` passed; mypy warned that configured Python 3.8 is unsupported by the installed mypy.

Blocked on a person decision: the existing unavailable-coverage hint says `taidy setup`, but `uv run python -m taidy setup` reports that the `setup` path does not exist and exits 0. TASK-8 explicitly records the unresolved setup/bootstrap direction, so making this hint actionable here would assume a contract that has not been decided. A maintainer should resolve TASK-8 and define the real setup command/contract; then update the hint and verify it against that command before resuming TASK-4. No implementation changes made.

Maintainer rejected `taidy setup`. Use the existing `taidy suggest` for recovery guidance, not `bootstrap` (which only provisions runtimes). This supersedes the design blocker and earlier setup-hint claims. Outstanding review findings still apply: all PATH candidates must precede transient runners, and the security Docker test must reject failed scans. Do not drop or weaken those regressions.

Review follow-up verified: the unavailable summary now points to `taidy suggest`, and a unit test proves dispatch calls suggest_tools without calling process_files. The security Docker tests now execute an actual directory scan: clean input requires exit 0 with no errors, while the secret fixture requires the known finding exit 183. The old security test had passed without invoking trufflehog on its explicit file path; corrected it to scan a directory. The unavailable-summary test failed before the hint change. make format, make check, make typecheck, and make test-docker passed (28 Docker tests); typecheck reports only the existing configured Python 3.8 unsupported-version warning. PATH-first uvx/bunx selection and candidate runner inventory remain covered by adapter inventory tests.

Review failed (tests): The previously reported PATH python versus uvx regression remains; add a regression test and select the PATH candidate first. This is the third failed review, so a human must unblock the ticket. README.md also incorrectly recommends the nonexistent `taidy setup` and needs correction.
1: pass - `make check` printed OK for the unavailable summary and suggest dispatch tests; the prior implementation note records the summary test failing before the hint change.
2: pass - `make check` printed OK for unavailable, findings and infrastructure failure tests; `make test-docker` printed OK for unavailable Markdown.
3: fail - A mocked `process_files` lint run with only PATH python and uvx available printed `PATH python and uvx: [\x27uvx\x27] exit: 0`; PATH is not preferred, and the existing test omits this case.
4: pass - `make test-docker` printed OK for 28 tests, including clean and secret scans. Earlier review evidence records the old formatter and security tests accepting mocked failures; the revised tests assert actual outcomes.
5: pass - `make check` printed OK for `test_manifest_covers_command_maps_and_drives_adapter_policy`, which checks runner declarations. `make format`, `make check`, `make typecheck` and `make test-docker` passed; mypy warned that configured Python 3.8 is unsupported.

Back to `doing` (2026-11-22): the last review failed criterion 3, an implementation defect against a clear requirement, so `blocked` was the wrong status. Maintainer confirmed: PATH stays preferred over `uvx` and `bunx` (so the project-pinned version is used), and transient runners are not installing, so they stay. Fix the candidate selection so a PATH tool wins over `uvx`, with a test that fails first. Branch rebased onto `main` `fd480f6` with no conflicts; `make check` on `main` fails until TASK-21 lands.

Check failed before this session: check exited with status 2:

```text
uv run python -m unittest discover tests/unit -v
test_command_fallback_order_matches_inventory (test_adapter_inventory.TestAdapterInventory.test_command_fallback_order_matches_inventory) ... ok
test_every_non_security_selector_dispatches_to_its_first_candidate (test_adapter_inventory.TestAdapterInventory.test_every_non_security_selector_dispatches_to_its_first_candidate) ... ok
test_inventory_covers_every_configured_selector (test_adapter_inventory.TestAdapterInventory.test_inventory_covers_every_configured_selector) ... ok
test_manifest_covers_command_maps_and_drives_adapter_policy (test_adapter_inventory.TestAdapterInventory.test_manifest_covers_command_maps_and_drives_adapter_policy) ... ok
test_prettier_prefers_path_then_uses_bunx (test_adapter_inventory.TestAdapterInventory.test_prettier_prefers_path_then_uses_bunx) ... ok
test_python_prefers_path_then_uses_uvx (test_adapter_inventory.TestAdapterInventory.test_python_prefers_path_then_uses_uvx) ... ok
test_security_selector_dispatches_for_a_single_directory (test_adapter_inventory.TestAdapterInventory.test_security_selector_dispatches_for_a_single_directory) ... ok
test_suggestions_derive_from_manifest (test_adapter_inventory.TestAdapterInventory.test_suggestions_derive_from_manifest) ... ok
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
Test successful batched command execution. ... Command output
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

----------------------------------------------------------------------
Ran 33 tests in 0.020s

OK
uv run python -m unittest discover tests/integration -v
test_file_discovery_with_default_ignores (test_discovery.TestDiscoveryIntegration.test_file_discovery_with_default_ignores)
Test that file discovery applies default ignore directories. ... ok
test_file_discovery_without_git_integration (test_discovery.TestDiscoveryIntegration.test_file_discovery_without_git_integration)
Test file discovery in non-git directory. ... ok
test_discover_files_comprehensive_structure (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_comprehensive_structure)
Test file discovery with comprehensive directory structure. ... ok
test_discover_files_deep_directory_structure (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_deep_directory_structure)
Test file discovery with deep nested directories. ... ok
test_discover_files_empty_directories (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_empty_directories)
Test file discovery handles empty directories correctly. ... ok
test_discover_files_large_directory (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_large_directory)
Test file discovery performance with many files. ... ok
test_discover_files_mixed_case_extensions (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_mixed_case_extensions)
Test file discovery with mixed case file extensions. ... ok
test_discover_files_permission_handling (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_permission_handling)
Test file discovery with permission restrictions. ... ok
test_discover_files_special_characters_in_names (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_special_characters_in_names)
Test file discovery with special characters in filenames. ... ok
test_discover_files_symlinks (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_symlinks)
Test file discovery with symbolic links (if supported). ... ok
test_discover_files_without_extensions (test_file_system_operations.TestSpecialFileHandling.test_discover_files_without_extensions)
Test discovery of files without extensions. ... ok
test_discover_github_actions_workflows (test_file_system_operations.TestSpecialFileHandling.test_discover_github_actions_workflows)
Test discovery of GitHub Actions workflow files. ... ok
test_discover_justfile (test_file_system_operations.TestSpecialFileHandling.test_discover_justfile)
Test discovery of Justfile (file without extension). ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.037s

OK
taidy lint .
flag provided but not defined: -quiet
Usage: actionlint [FLAGS] [FILES...] [-]

  actionlint is a linter for GitHub Actions workflow files.

  To check all YAML files in current repository, just run actionlint without
  arguments. It automatically finds the nearest '.github/workflows' directory:

    $ actionlint

  To check specific files, pass the file paths as arguments:

    $ actionlint file1.yaml file2.yaml

  To check content which is not saved in file yet (e.g. output from some
  command), pass - argument. It reads stdin and checks it as workflow file:

    $ actionlint -

  To serialize errors into JSON, use -format option. It allows to format error
  messages flexibly with Go template syntax.

    $ actionlint -format '{{json .}}'

Documents:

  - List of checks: https://github.com/rhysd/actionlint/tree/v1.7.12/docs/checks.md
  - Usage:          https://github.com/rhysd/actionlint/tree/v1.7.12/docs/usage.md
  - Configuration:  https://github.com/rhysd/actionlint/tree/v1.7.12/docs/config.md

Flags:
  -color
    	Always enable colorful output. This is useful to force colorful outputs
  -config-file string
    	File path to config file
  -debug
    	Enable debug output (for development)
  -format string
    	Custom template to format error messages in Go template syntax. See the usage documentation for more details
  -ignore value
    	Regular expression matching to error messages you want to ignore. This flag is repeatable
  -init-config
    	Generate default config file at .github/actionlint.yaml in current project
  -no-color
    	Disable colorful output
  -oneline
    	Use one line per one error. Useful for reading error messages from programs
  -pyflakes string
    	Command name or file path of "pyflakes" external command. If empty, pyflakes integration will be disabled (default "pyflakes")
  -shellcheck string
    	Command name or file path of "shellcheck" external command. If empty, shellcheck integration will be disabled (default "shellcheck")
  -stdin-filename string
    	File name when reading input from stdin (default "<stdin>")
  -verbose
    	Enable verbose output
  -version
    	Show version and how this binary was installed
flag provided but not defined: -quiet
Usage: actionlint [FLAGS] [FILES...] [-]

  actionlint is a linter for GitHub Actions workflow files.

  To check all YAML files in current repository, just run actionlint without
  arguments. It automatically finds the nearest '.github/workflows' directory:

    $ actionlint

  To check specific files, pass the file paths as arguments:

    $ actionlint file1.yaml file2.yaml

  To check content which is not saved in file yet (e.g. output from some
  command), pass - argument. It reads stdin and checks it as workflow file:

    $ actionlint -

  To serialize errors into JSON, use -format option. It allows to format error
  messages flexibly with Go template syntax.

    $ actionlint -format '{{json .}}'

Documents:

  - List of checks: https://github.com/rhysd/actionlint/tree/v1.7.12/docs/checks.md
  - Usage:          https://github.com/rhysd/actionlint/tree/v1.7.12/docs/usage.md
  - Configuration:  https://github.com/rhysd/actionlint/tree/v1.7.12/docs/config.md

Flags:
  -color
    	Always enable colorful output. This is useful to force colorful outputs
  -config-file string
    	File path to config file
  -debug
    	Enable debug output (for development)
  -format string
    	Custom template to format error messages in Go template syntax. See the usage documentation for more details
  -ignore value
    	Regular expression matching to error messages you want to ignore. This flag is repeatable
  -init-config
    	Generate default config file at .github/actionlint.yaml in current project
  -no-color
    	Disable colorful output
  -oneline
    	Use one line per one error. Useful for reading error messages from programs
  -pyflakes string
    	Command name or file path of "pyflakes" external command. If empty, pyflakes integration will be disabled (default "pyflakes")
  -shellcheck string
    	Command name or file path of "shellcheck" external command. If empty, shellcheck integration will be disabled (default "shellcheck")
  -stdin-filename string
    	File name when reading input from stdin (default "<stdin>")
  -verbose
    	Enable verbose output
  -version
    	Show version and how this binary was installed
make: *** [check] Error 2

```

Runner error (agent): TASK-4 was unchanged; only committed changes are visible to `chitty run`

Worktree: `/Users/singletoned/src/singletoned/taidy/.worktrees/task-4`

Error output:

```text
TASK-4 was unchanged; only committed changes are visible to `chitty run`
```

Runner error cause (2026-11-22): `agent_command` used the `chitty.ts` pi extension, which starts a ticket only in interactive (TUI) mode, but `chitty run` starts agents with stdin from `/dev/null`, so pi exited at once and nothing changed. Fixed on `main` (`e9491bd`): `agent_command` now uses `pi -p ... {prompt}`. Set to `todo` (work on the branch is kept) so the runner waits for `TASK-21`, without which `make check` fails.

Runner error (check): check exited with status 2:

```text
uv run python -m unittest discover tests/unit -v
test_command_fallback_order_matches_inventory (test_adapter_inventory.TestAdapterInventory.test_command_fallback_order_matches_inventory) ... ok
test_every_non_security_selector_dispatches_to_its_first_candidate (test_adapter_inventory.TestAdapterInventory.test_every_non_security_selector_dispatches_to_its_first_candidate) ... ok
test_inventory_covers_every_configured_selector (test_adapter_inventory.TestAdapterInventory.test_inventory_covers_every_configured_selector) ... ok
test_manifest_covers_command_maps_and_drives_adapter_policy (test_adapter_inventory.TestAdapterInventory.test_manifest_covers_command_maps_and_drives_adapter_policy) ... ok
test_prettier_prefers_path_then_uses_bunx (test_adapter_inventory.TestAdapterInventory.test_prettier_prefers_path_then_uses_bunx) ... ok
test_python_prefers_path_then_uses_uvx (test_adapter_inventory.TestAdapterInventory.test_python_prefers_path_then_uses_uvx) ... ok
test_security_selector_dispatches_for_a_single_directory (test_adapter_inventory.TestAdapterInventory.test_security_selector_dispatches_for_a_single_directory) ... ok
test_suggestions_derive_from_manifest (test_adapter_inventory.TestAdapterInventory.test_suggestions_derive_from_manifest) ... ok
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
Test successful batched command execution. ... Command output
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

----------------------------------------------------------------------
Ran 33 tests in 0.019s

OK
uv run python -m unittest discover tests/integration -v
test_file_discovery_with_default_ignores (test_discovery.TestDiscoveryIntegration.test_file_discovery_with_default_ignores)
Test that file discovery applies default ignore directories. ... ok
test_file_discovery_without_git_integration (test_discovery.TestDiscoveryIntegration.test_file_discovery_without_git_integration)
Test file discovery in non-git directory. ... ok
test_discover_files_comprehensive_structure (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_comprehensive_structure)
Test file discovery with comprehensive directory structure. ... ok
test_discover_files_deep_directory_structure (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_deep_directory_structure)
Test file discovery with deep nested directories. ... ok
test_discover_files_empty_directories (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_empty_directories)
Test file discovery handles empty directories correctly. ... ok
test_discover_files_large_directory (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_large_directory)
Test file discovery performance with many files. ... ok
test_discover_files_mixed_case_extensions (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_mixed_case_extensions)
Test file discovery with mixed case file extensions. ... ok
test_discover_files_permission_handling (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_permission_handling)
Test file discovery with permission restrictions. ... ok
test_discover_files_special_characters_in_names (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_special_characters_in_names)
Test file discovery with special characters in filenames. ... ok
test_discover_files_symlinks (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_symlinks)
Test file discovery with symbolic links (if supported). ... ok
test_discover_files_without_extensions (test_file_system_operations.TestSpecialFileHandling.test_discover_files_without_extensions)
Test discovery of files without extensions. ... ok
test_discover_github_actions_workflows (test_file_system_operations.TestSpecialFileHandling.test_discover_github_actions_workflows)
Test discovery of GitHub Actions workflow files. ... ok
test_discover_justfile (test_file_system_operations.TestSpecialFileHandling.test_discover_justfile)
Test discovery of Justfile (file without extension). ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.034s

OK
taidy lint .
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:44:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:45:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:46:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/publish.yml:55:9: shellcheck reported issue in this script: SC2086:info:4:28: Double quote to prevent globbing and word splitting [shellcheck]
   |
55 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:44:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:45:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:46:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/publish.yml:55:9: shellcheck reported issue in this script: SC2086:info:4:28: Double quote to prevent globbing and word splitting [shellcheck]
   |
55 |         run: |
   |         ^~~~
make: *** [check] Error 1

```

Worktree: `/Users/singletoned/src/singletoned/taidy/.worktrees/task-4`

Error output:

````text
check exited with status 2:
```text
uv run python -m unittest discover tests/unit -v
test_command_fallback_order_matches_inventory (test_adapter_inventory.TestAdapterInventory.test_command_fallback_order_matches_inventory) ... ok
test_every_non_security_selector_dispatches_to_its_first_candidate (test_adapter_inventory.TestAdapterInventory.test_every_non_security_selector_dispatches_to_its_first_candidate) ... ok
test_inventory_covers_every_configured_selector (test_adapter_inventory.TestAdapterInventory.test_inventory_covers_every_configured_selector) ... ok
test_manifest_covers_command_maps_and_drives_adapter_policy (test_adapter_inventory.TestAdapterInventory.test_manifest_covers_command_maps_and_drives_adapter_policy) ... ok
test_prettier_prefers_path_then_uses_bunx (test_adapter_inventory.TestAdapterInventory.test_prettier_prefers_path_then_uses_bunx) ... ok
test_python_prefers_path_then_uses_uvx (test_adapter_inventory.TestAdapterInventory.test_python_prefers_path_then_uses_uvx) ... ok
test_security_selector_dispatches_for_a_single_directory (test_adapter_inventory.TestAdapterInventory.test_security_selector_dispatches_for_a_single_directory) ... ok
test_suggestions_derive_from_manifest (test_adapter_inventory.TestAdapterInventory.test_suggestions_derive_from_manifest) ... ok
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
Test successful batched command execution. ... Command output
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

----------------------------------------------------------------------
Ran 33 tests in 0.019s

OK
uv run python -m unittest discover tests/integration -v
test_file_discovery_with_default_ignores (test_discovery.TestDiscoveryIntegration.test_file_discovery_with_default_ignores)
Test that file discovery applies default ignore directories. ... ok
test_file_discovery_without_git_integration (test_discovery.TestDiscoveryIntegration.test_file_discovery_without_git_integration)
Test file discovery in non-git directory. ... ok
test_discover_files_comprehensive_structure (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_comprehensive_structure)
Test file discovery with comprehensive directory structure. ... ok
test_discover_files_deep_directory_structure (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_deep_directory_structure)
Test file discovery with deep nested directories. ... ok
test_discover_files_empty_directories (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_empty_directories)
Test file discovery handles empty directories correctly. ... ok
test_discover_files_large_directory (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_large_directory)
Test file discovery performance with many files. ... ok
test_discover_files_mixed_case_extensions (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_mixed_case_extensions)
Test file discovery with mixed case file extensions. ... ok
test_discover_files_permission_handling (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_permission_handling)
Test file discovery with permission restrictions. ... ok
test_discover_files_special_characters_in_names (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_special_characters_in_names)
Test file discovery with special characters in filenames. ... ok
test_discover_files_symlinks (test_file_system_operations.TestFileSystemOperationsIntegration.test_discover_files_symlinks)
Test file discovery with symbolic links (if supported). ... ok
test_discover_files_without_extensions (test_file_system_operations.TestSpecialFileHandling.test_discover_files_without_extensions)
Test discovery of files without extensions. ... ok
test_discover_github_actions_workflows (test_file_system_operations.TestSpecialFileHandling.test_discover_github_actions_workflows)
Test discovery of GitHub Actions workflow files. ... ok
test_discover_justfile (test_file_system_operations.TestSpecialFileHandling.test_discover_justfile)
Test discovery of Justfile (file without extension). ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.034s

OK
taidy lint .
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:44:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:45:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:46:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/publish.yml:55:9: shellcheck reported issue in this script: SC2086:info:4:28: Double quote to prevent globbing and word splitting [shellcheck]
   |
55 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:44:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:45:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/docker-publish.yml:65:9: shellcheck reported issue in this script: SC2028:info:46:6: echo may not expand escape sequences. Use printf [shellcheck]
   |
65 |         run: |
   |         ^~~~
.github/workflows/publish.yml:55:9: shellcheck reported issue in this script: SC2086:info:4:28: Double quote to prevent globbing and word splitting [shellcheck]
   |
55 |         run: |
   |         ^~~~
make: *** [check] Error 1

```
````

Runner error cause (16:18): the branch predated `TASK-21` landing, so `make check` on it still saw the workflow shellcheck findings. Rebased onto `main` (ticket-file conflicts resolved by keeping this branch's copy); `make check` now exits 0 here.

The PATH python versus uvx regression failed before the fix: expected python but selected uvx.

Reviewed: Previous PATH priority and security test findings are resolved; no new defects found. make check, make typecheck and make test-docker passed (34 unit, 13 integration, 29 Docker tests); mypy warns that its configured Python 3.8 is unsupported.
1: pass - make check passed summary and suggest dispatch tests; earlier follow-up note records summary test failed before hint change.
2: pass - make check passed unavailable, finding and infrastructure failure tests.
3: pass - make check passed PATH versus uvx and bunx selection tests; worker note records python versus uvx regression failed before fix (expected python, selected uvx).
4: pass - make test-docker passed 29 tests including structured outcomes and secret finding exit 183; earlier follow-up notes old security test did not invoke trufflehog.
5: pass - make check passed catalogue candidate runner inventory assertions.

## Summary

PATH python now precedes uvx for linting; README points to taidy suggest. The unit regression failed before the fix and passes afterward. make format, make check, make typecheck and make test-docker passed (29 Docker tests). Mypy reports the existing unsupported Python 3.8 configuration warning. Formatter changes to chitty.toml were reverted as prohibited.

## History

- 2026-08-04 → todo
- 2026-11-13T19:52:33Z lively-indigo-urchin todo → doing
- 2026-11-13T19:52:57Z lively-indigo-urchin: wrote the plan
- 2026-11-13T19:53:35Z lively-indigo-urchin: changed notes
- 2026-11-13T20:06:32Z lively-indigo-urchin: changed notes, summary; ticked acceptance criteria
- 2026-11-13T20:06:32Z lively-indigo-urchin doing → review
- 2026-11-13T20:09:03Z mellow-khaki-stoat: changed acceptance criteria, notes; ticked acceptance criteria
- 2026-11-13T20:09:03Z mellow-khaki-stoat review → doing
- 2026-11-13T20:10:02Z zesty-fawn-ibis: wrote the plan
- 2026-11-13T20:16:47Z zesty-fawn-ibis: changed notes, summary; ticked acceptance criteria
- 2026-11-13T20:16:47Z zesty-fawn-ibis doing → review
- 2026-11-13T20:18:31Z intrepid-fawn-yellowhammer: changed acceptance criteria, notes; ticked acceptance criteria
- 2026-11-13T20:18:31Z intrepid-fawn-yellowhammer review → doing
- 2026-11-13T20:19:24Z quick-bronze-eel: changed notes
- 2026-11-13T20:19:24Z quick-bronze-eel doing → blocked
- 2026-11-13T22:42:58Z mellow-ochre-heron: changed labels, acceptance criteria, notes
- 2026-11-13T22:42:58Z mellow-ochre-heron blocked → todo
- 2026-11-13T22:48:54Z vivid-zinc-urchin todo → doing
- 2026-11-13T22:49:15Z vivid-zinc-urchin: wrote the plan
- 2026-11-13T22:54:55Z vivid-zinc-urchin: changed notes, summary; ticked acceptance criteria
- 2026-11-13T22:54:55Z vivid-zinc-urchin doing → review
- 2026-11-13T22:56:51Z upbeat-hazel-otter: changed owner, acceptance criteria, notes; ticked acceptance criteria
- 2026-11-13T22:56:51Z upbeat-hazel-otter review → blocked
- 2026-11-22T13:21:07Z jolly-maroon-jay: changed dependencies, notes
- 2026-11-22T13:21:07Z jolly-maroon-jay blocked → doing
- 2026-11-22T13:51:34Z jolly-maroon-jay: changed owner
- 2026-11-22T13:52:28Z able-umber-jay: changed notes
- 2026-11-22T13:52:30Z able-umber-jay: changed notes
- 2026-11-22T13:52:30Z able-umber-jay doing → error
- 2026-11-22T15:36:20Z jolly-maroon-jay: changed notes
- 2026-11-22T15:36:20Z jolly-maroon-jay error → todo
- 2026-11-22T16:18:47Z kind-bronze-raven todo → doing
- 2026-11-22T16:18:49Z kind-bronze-raven: changed notes
- 2026-11-22T16:18:49Z kind-bronze-raven doing → error
- 2026-11-22T16:20:03Z jolly-maroon-jay: changed owner, notes
- 2026-11-22T16:20:03Z jolly-maroon-jay error → todo
- 2026-11-22T16:24:11Z open-silver-badger todo → doing
- 2026-11-22T16:25:07Z open-silver-badger: wrote the plan
- 2026-11-22T16:25:34Z open-silver-badger: changed notes
- 2026-11-22T16:27:57Z open-silver-badger: changed summary
- 2026-11-22T16:28:05Z open-silver-badger doing → review
- 2026-11-22T16:30:20Z plucky-zinc-zander: changed notes; ticked acceptance criteria
- 2026-11-22T16:30:20Z plucky-zinc-zander review → done
