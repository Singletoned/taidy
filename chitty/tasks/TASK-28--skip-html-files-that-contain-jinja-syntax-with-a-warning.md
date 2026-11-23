---
title: Skip `.html` files that contain Jinja syntax, with a warning
status: done
labels:
  - formatting
depends_on:
  - TASK-21
  - TASK-24
created: 2026-11-22
---

## Description

In injustice-league, `taidy .` ran Prettier over Jinja templates saved as `.html`. It joined `{% extends %}{% block %}` tags onto one line, split `{% if %}` tags inside attributes, and then failed on a `<tr>` whose cells came from a macro ("Unexpected closing tag tr"), leaving some files rewritten and others not.

Decision (2026-11-22): do not format or lint a plain `.html` file whose bytes contain `{%` or `{{`. This also catches Angular and Handlebars interpolation, which is intended. A file with only `{# ... #}` comments is not skipped.

### What to build

- A pure helper `has_template_syntax(content: bytes) -> bool` in `taidy/cli.py`. It works on bytes, so non-UTF-8 files never raise.
- In `process_files`, in the grouping loop near line 1489, after the `JINJA_HTML_SUFFIX` mapping, when `mapped_ext == ".html"` (so `*.jinja.html`, which has no adapter, is not read, and `.HTML` counts), read the file with `Path(file).read_bytes()`. If `has_template_syntax` is true:
  - append exactly `f"{file}: template syntax in .html; rename to .jinja.html or .j2"` to `not_checked`;
  - log exactly `logger.warning(f"{file}: template syntax in .html; rename to .jinja.html or .j2")` once per file, the same text as the `not_checked` entry (do not use `warned_extensions`), because without `--json` the warning is the only visible output;
  - `continue`, so the file is never grouped and does not also get a "no adapter" entry.
- In the unit test, scope call assertions to the Prettier command signature, because other selectors (such as the TruffleHog `.security` selector, until `TASK-24` lands) may also receive files. This covers explicit files and directory discovery, in every mode, because both reach the same loop. A skipped file does not change the exit code.
- Keep the existing handling of missing inputs: `process_files` already drops explicitly named paths that do not exist before grouping, so the new read never sees them. Do not catch errors from the new read; any `OSError` it raises (for example a permission error, or a file deleted after discovery) propagates. `test_every_non_security_selector_dispatches_to_its_first_candidate` (`TASK-24` renames it to drop `non_security`) in `tests/unit/test_adapter_inventory.py` passes a `fixture.html` that does not exist, and it already patches `taidy.cli.Path.read_bytes` to return `b""` (line 196); keep that patch and do not add a second one.

### Property testing

Use Hypothesis, with `@given` inside `unittest.TestCase`. `TASK-15` adds it; if this lands first, add `hypothesis` to `[dependency-groups] dev` and update `uv.lock` (the runtime stays standard-library only).

Properties of `has_template_syntax`:

- For any `base` from `st.binary()`, any position `pos` in `range(len(base) + 1)` and any marker from `st.sampled_from([b"{%", b"{{"])`, `base[:pos] + marker + base[pos:]` gives `True`.
- For any bytes with no `{` (`st.binary()` with byte `0x7b` removed), the result is `False`.
- Fixed examples: `b"{}"`, `b"{ %"`, `b"{"`, `b"%}"` and `b"{# note #}"` give `False`. These reject an implementation that matches a lone `{` or a `{#` comment.

### Out of scope

Formatting templates (`*.jinja.html` has no adapter); `.htm`, `.vue`, `.svelte` and other extensions; configuration to turn the check off.

## Acceptance Criteria

- [ ] `tests/unit` has the two Hypothesis properties and the fixed `False` examples (including `b"{# note #}"`) for `has_template_syntax`.
- [ ] A unit test builds a real temporary directory holding `page.html` (plain HTML), `base.html` (`{% extends "x.html" %}{% block a %}{% endblock %}`) , `BASE2.HTML` (containing `{{ x }}`) and `t.jinja.html` (containing `{%`). It patches `taidy.cli.is_command_available` to `True` and `taidy.cli.execute_batched_command` with `return_value=0`. For each of `Mode.FORMAT`, `Mode.LINT` and `Mode.BOTH` (`subTest`), and for both the directory and `base.html` passed explicitly: no Prettier call receives `base.html` or `t.jinja.html`, a Prettier call receives `page.html` (directory case), `not_checked` has the `base.html` entry, plus `t.jinja.html: no adapter for <mode>` in the directory case only, and nothing for `page.html`, exactly one `logger.warning` call has the text `<base.html path>: template syntax in .html; rename to .jinja.html or .j2` (count matching calls; in the directory case other warnings, including the `BASE2.HTML` one and the `.jinja.html` no-adapter warning, are also expected), and the exit code is 0. It fails today. In the directory case `BASE2.HTML` is skipped like `base.html`, with its own `not_checked` entry and warning, so the suffix check must ignore case.
- [ ] A Docker test in `tests/docker_tests/test_html.py`, in the `node18` environment (which has Prettier), runs `taidy format` on a Jinja `.html` file that Prettier would rewrite (`{% extends %}`, `{% block %}` and `{% endblock %}` on separate lines). It asserts the file is byte-for-byte unchanged, exit 0, and `template syntax in .html` in stdout or stderr. It fails today, and the review note quotes `make test-docker` showing it passing.

## Plan

Add byte-level template detection and skip HTML templates during grouping; add property, orchestration and Docker regression tests, verify failures before the fix, then run formatting and checks.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/injustice-league

Taidy already routes `*.jinja.html` to `djlint` (`JINJA_HTML_SUFFIX`, `taidy/cli.py:91`, adapter manifest status `unavailable`). Plain `.html` goes to Prettier regardless of content.

Runner error (check): check exited with status 2:

```text
uv run python -m unittest discover tests/unit -v
test_command_fallback_order_matches_inventory (test_adapter_inventory.TestAdapterInventory.test_command_fallback_order_matches_inventory) ... ok
test_every_non_security_selector_dispatches_to_its_first_candidate (test_adapter_inventory.TestAdapterInventory.test_every_non_security_selector_dispatches_to_its_first_candidate) ... ok
test_inventory_covers_every_configured_selector (test_adapter_inventory.TestAdapterInventory.test_inventory_covers_every_configured_selector) ... ok
test_manifest_covers_command_maps_and_drives_adapter_policy (test_adapter_inventory.TestAdapterInventory.test_manifest_covers_command_maps_and_drives_adapter_policy) ... ok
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
test_directory_tools_receive_only_discovered_files (test_linter_execution.TestProcessFilesOrchestration.test_directory_tools_receive_only_discovered_files)
Formatter traversal must not escape Taidy's discovery policy. ... ok
test_failed_command_is_rerun_before_reporting_failure (test_linter_execution.TestProcessFilesOrchestration.test_failed_command_is_rerun_before_reporting_failure)
Fix-capable tools should get one settling rerun before taidy fails. ... ok
test_formatting_fails_when_files_do_not_stabilize (test_linter_execution.TestProcessFilesOrchestration.test_formatting_fails_when_files_do_not_stabilize)
An endlessly changing file is reported as an infrastructure failure. ... ok
test_formatting_retries_changed_files_until_stable (test_linter_execution.TestProcessFilesOrchestration.test_formatting_retries_changed_files_until_stable)
Formatters rerun files changed by a successful formatting pass. ... ok
test_recognized_file_without_tools_is_not_checked_without_failure (test_linter_execution.TestProcessFilesOrchestration.test_recognized_file_without_tools_is_not_checked_without_failure)
Recognized files remain successful best-effort outcomes when tools are absent. ... No available tool for .py lint, format; files were not checked
ok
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
Ran 28 tests in 0.018s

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
Ran 13 tests in 0.033s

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

Worktree: `/Users/singletoned/src/singletoned/taidy/.worktrees/task-28`

Error output:

````text
check exited with status 2:
```text
uv run python -m unittest discover tests/unit -v
test_command_fallback_order_matches_inventory (test_adapter_inventory.TestAdapterInventory.test_command_fallback_order_matches_inventory) ... ok
test_every_non_security_selector_dispatches_to_its_first_candidate (test_adapter_inventory.TestAdapterInventory.test_every_non_security_selector_dispatches_to_its_first_candidate) ... ok
test_inventory_covers_every_configured_selector (test_adapter_inventory.TestAdapterInventory.test_inventory_covers_every_configured_selector) ... ok
test_manifest_covers_command_maps_and_drives_adapter_policy (test_adapter_inventory.TestAdapterInventory.test_manifest_covers_command_maps_and_drives_adapter_policy) ... ok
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
test_directory_tools_receive_only_discovered_files (test_linter_execution.TestProcessFilesOrchestration.test_directory_tools_receive_only_discovered_files)
Formatter traversal must not escape Taidy's discovery policy. ... ok
test_failed_command_is_rerun_before_reporting_failure (test_linter_execution.TestProcessFilesOrchestration.test_failed_command_is_rerun_before_reporting_failure)
Fix-capable tools should get one settling rerun before taidy fails. ... ok
test_formatting_fails_when_files_do_not_stabilize (test_linter_execution.TestProcessFilesOrchestration.test_formatting_fails_when_files_do_not_stabilize)
An endlessly changing file is reported as an infrastructure failure. ... ok
test_formatting_retries_changed_files_until_stable (test_linter_execution.TestProcessFilesOrchestration.test_formatting_retries_changed_files_until_stable)
Formatters rerun files changed by a successful formatting pass. ... ok
test_recognized_file_without_tools_is_not_checked_without_failure (test_linter_execution.TestProcessFilesOrchestration.test_recognized_file_without_tools_is_not_checked_without_failure)
Recognized files remain successful best-effort outcomes when tools are absent. ... No available tool for .py lint, format; files were not checked
ok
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
Ran 28 tests in 0.018s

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
Ran 13 tests in 0.033s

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
````

Runner error cause: `main` fails `make check` until TASK-21 lands (actionlint `-quiet`, and `make check` using the global `taidy` of the main checkout). This ticket now depends on TASK-21.

Planning needed: criterion 2 requires `t.jinja.html` to be grouped for djlint both when the directory is passed and when only `base.html` is passed. `process_files` expands only supplied inputs, so the latter would process an unrequested sibling. Decide whether the djlint assertion applies only to the directory case. The description also says a missing file read error propagates, but `process_files` skips missing explicit inputs before grouping. Decide whether existing missing-input behavior must change or only read errors after discovery propagate. No implementation or regression verification was performed.

The djlint adapter was removed on main (commit `38bb46b`): `*.jinja.html` now gets a `no adapter` entry in `not_checked` and no command. Criterion 2 and the description now say so, which settles the first planning question (the `t.jinja.html` assertion applies to the directory case only). The missing-file question is still open.

Planner decision on the missing-file question: existing missing-input behaviour stays; only errors from the new read itself propagate, uncaught. Both planning questions are now settled.

Cold read (2026-11-22) found: with `.html` in `SECURITY_EXTENSIONS`, `LINT`/`BOTH` send `t.jinja.html` to TruffleHog, so criterion 2 cannot pass until `TASK-24` removes it; this ticket now depends on `TASK-24`. Warning count clarified; line numbers updated.

Cold read 2 found: `{#` comments and upper-case `.HTML` were untested, and the `execute_batched_command` mock had no return value. Criteria 1 and 2 now cover them (discovery does find `BASE2.HTML`, checked).

Cold read 3 found: the warning text was unspecified, but criterion 3 greps the plain output for `template syntax in .html`, which only the warning prints. The warning text is now fixed and criterion 2 asserts it.

Cold read 4 found only that criterion 2 said `logger.warning` is called exactly once, which is false in the directory case; it now counts matching calls (the reader's own wording). No other findings, so the ticket moves to todo.

Partial implementation: property test initially failed with ImportError for missing helper; now passes. Formatting passes. Orchestration and Docker regression tests and full verification remain to be completed.

Regression evidence: removing the grouping skip makes all six unit dispatch subtests fail because Prettier receives base.html. The Docker test without the skip fails because Prettier joins the extends and block lines; with the fix, make test-docker reports Ran 30 tests in 31.323s, OK. make test, make typecheck, make check and make format pass; mypy warns its installed version does not support the configured Python 3.8 target.

Reviewed: Complete diff inspected; no defects found.
1: pass - `make test` reports all property and fixed-example tests ok; worker regression evidence records missing helper ImportError before implementation.
2: pass - `make test` reports `test_html_templates_are_skipped ... ok`; worker regression evidence records all six subtests failing without the grouping skip.
3: pass - `make test-docker` reports `test_jinja_html_is_unchanged ... ok`, `Ran 30 tests in 25.798s`, `OK`; worker regression evidence records Prettier joining the lines without the skip.

## Summary

Skip plain HTML containing template markers, warn per file, and cover byte properties, all dispatch modes and Docker Prettier behavior. Regression failures verified before the fix; format, test, Docker, typecheck and check pass.

## History

- 2026-11-22T11:05:04Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:04Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:42Z jolly-maroon-jay: changed labels, notes
- 2026-11-22T11:15:15Z jolly-maroon-jay: changed title, description, acceptance criteria
- 2026-11-22T11:22:21Z jolly-maroon-jay backlog → cold-read
- 2026-11-22T11:23:55Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T11:23:55Z jolly-maroon-jay cold-read → planning
- 2026-11-22T11:24:32Z jolly-maroon-jay planning → cold-read
- 2026-11-22T11:25:02Z jolly-maroon-jay: changed description
- 2026-11-22T11:25:02Z jolly-maroon-jay cold-read → todo
- 2026-11-22T13:14:02Z lively-ginger-raven todo → doing
- 2026-11-22T13:14:05Z lively-ginger-raven: changed notes
- 2026-11-22T13:14:05Z lively-ginger-raven doing → error
- 2026-11-22T13:14:48Z jolly-maroon-jay: changed dependencies, notes
- 2026-11-22T13:14:48Z jolly-maroon-jay error → todo
- 2026-11-22T16:51:35Z lively-ebony-stoat todo → doing
- 2026-11-22T16:53:01Z lively-ebony-stoat: changed owner, notes
- 2026-11-22T16:53:01Z lively-ebony-stoat doing → planning
- 2026-11-22T22:01:06Z jolly-maroon-jay: changed description, acceptance criteria, notes
- 2026-11-22T22:44:54Z jolly-maroon-jay: changed description, notes
- 2026-11-22T22:44:54Z jolly-maroon-jay planning → cold-read
- 2026-11-22T22:47:13Z jolly-maroon-jay: changed dependencies, description, acceptance criteria, notes
- 2026-11-22T22:51:24Z jolly-maroon-jay: changed description, acceptance criteria, notes
- 2026-11-22T22:53:12Z jolly-maroon-jay: changed description, acceptance criteria, notes
- 2026-11-22T22:54:30Z jolly-maroon-jay: changed owner, acceptance criteria, notes
- 2026-11-22T22:54:30Z jolly-maroon-jay cold-read → todo
- 2026-11-23T09:35:43Z brisk-dusky-marten todo → doing
- 2026-11-23T09:35:58Z brisk-dusky-marten: wrote the plan
- 2026-11-23T09:37:57Z brisk-dusky-marten: changed notes
- 2026-11-23T09:39:50Z brisk-dusky-marten: changed notes
- 2026-11-23T09:39:50Z brisk-dusky-marten: changed summary
- 2026-11-23T09:39:53Z brisk-dusky-marten doing → review
- 2026-11-23T09:41:03Z honest-dusky-dormouse: changed notes
- 2026-11-23T09:41:03Z honest-dusky-dormouse review → done
