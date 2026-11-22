---
title: Skip `.html` files that contain Jinja syntax, with a warning
status: doing
labels:
  - formatting
depends_on:
  - TASK-21
created: 2026-11-22
---

## Description

In injustice-league, `taidy .` ran Prettier over Jinja templates saved as `.html`. It joined `{% extends %}{% block %}` tags onto one line, split `{% if %}` tags inside attributes, and then failed on a `<tr>` whose cells came from a macro ("Unexpected closing tag tr"), leaving some files rewritten and others not.

Decision (2026-11-22): do not format or lint a plain `.html` file whose bytes contain `{%` or `{{`. This also catches Angular and Handlebars interpolation, which is intended. A file with only `{# ... #}` comments is not skipped.

### What to build

- A pure helper `has_template_syntax(content: bytes) -> bool` in `taidy/cli.py`. It works on bytes, so non-UTF-8 files never raise.
- In `process_files`, in the grouping loop near line 1436, after the `JINJA_HTML_SUFFIX` mapping, when `mapped_ext == ".html"` (so `*.jinja.html` still maps to djlint, and `.HTML` counts), read the file with `Path(file).read_bytes()`. If `has_template_syntax` is true:
  - append exactly `f"{file}: template syntax in .html; rename to .jinja.html or .j2"` to `not_checked`;
  - log one `logger.warning` naming the file, per file (do not use `warned_extensions`);
  - `continue`, so the file is never grouped and does not also get a "no adapter" entry.
- In the unit test, scope call assertions to the Prettier and djlint command signatures, because other selectors (such as the TruffleHog `.security` selector, until `TASK-24` lands) may also receive files. This covers explicit files and directory discovery, in every mode, because both reach the same loop. A skipped file does not change the exit code.
- Read errors such as a missing file propagate; do not catch them. `test_every_non_security_selector_dispatches_to_its_first_candidate` in `tests/unit/test_adapter_inventory.py` passes a `fixture.html` that does not exist, and it already patches `taidy.cli.Path.read_bytes` to return `b""` (line 136); keep that patch and do not add a second one.

### Property testing

Use Hypothesis, with `@given` inside `unittest.TestCase`. `TASK-15` adds it; if this lands first, add `hypothesis` to `[dependency-groups] dev` and update `uv.lock` (the runtime stays standard-library only).

Properties of `has_template_syntax`:

- For any `base` from `st.binary()`, any position `pos` in `range(len(base) + 1)` and any marker from `st.sampled_from([b"{%", b"{{"])`, `base[:pos] + marker + base[pos:]` gives `True`.
- For any bytes with no `{` (`st.binary()` with byte `0x7b` removed), the result is `False`.
- Fixed examples: `b"{}"`, `b"{ %"`, `b"{"` and `b"%}"` give `False`. These reject an implementation that matches a lone `{`.

### Out of scope

Formatting templates (djlint stays `unavailable` in the manifest); `.htm`, `.vue`, `.svelte` and other extensions; configuration to turn the check off.

## Acceptance Criteria

- [ ] `tests/unit` has the two Hypothesis properties and the fixed `False` examples for `has_template_syntax`.
- [ ] A unit test builds a real temporary directory holding `page.html` (plain HTML), `base.html` (`{% extends "x.html" %}{% block a %}{% endblock %}`) and `t.jinja.html` (containing `{%`). It patches `taidy.cli.is_command_available` to `True` and `taidy.cli.execute_batched_command`. For each of `Mode.FORMAT`, `Mode.LINT` and `Mode.BOTH` (`subTest`), and for both the directory and `base.html` passed explicitly: no Prettier call receives `base.html`, a Prettier call receives `page.html` (directory case), `t.jinja.html` is grouped for djlint, `not_checked` has exactly the `base.html` entry and nothing for `page.html`, `logger.warning` is called once naming `base.html`, and the exit code is 0. It fails today.
- [ ] A Docker test in `tests/docker_tests/test_html.py`, in the `node18` environment (which has Prettier), runs `taidy format` on a Jinja `.html` file that Prettier would rewrite (`{% extends %}`, `{% block %}` and `{% endblock %}` on separate lines). It asserts the file is byte-for-byte unchanged, exit 0, and `template syntax in .html` in stdout or stderr. It fails today, and the review note quotes `make test-docker` showing it passing.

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
