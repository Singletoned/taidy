---
title: Remove TruffleHog
status: cold-read
labels:
  - security
created: 2026-11-22
---

## Description

Remove TruffleHog from Taidy completely. Decision (2026-11-22): TruffleHog verifies by default, sending each suspected secret to that vendor's API (Lob in echonomicon's false-positive report), and Taidy runs it without asking. Taidy must not run a tool that sends file contents off the machine. Secret scanning returns later through `taidy security` with trivy (`TASK-18`), which scans locally.

Today, when `trufflehog` is on `PATH`:
- `discover_files_in_directory` adds files with `SECURITY_EXTENSIONS` or a `.env` name;
- `process_files` groups them under the `.security` selector;
- `lint` runs `trufflehog git` or `trufflehog filesystem`.

After this ticket, a `trufflehog` on `PATH` changes nothing: discovery, grouping, commands and output are what they are today without it.

Remove, in `taidy/cli.py`:
- `SECURITY_EXTENSIONS`;
- `_get_trufflehog_log_level`, `_strip_trufflehog_banner` and `_get_trufflehog_command`;
- the `.security` entry in `LINTER_MAP` (near line 995) and in the adapter manifest (near line 1134);
- the discovery special case (near line 749) and `use_security_adapter` in `process_files` (near line 1456);
- the `trufflehog` special cases in `execute_batched_command` and `_render_command`;
- the `trufflehog` install hints (near lines 1676 and 1691);
- the help text that lists security scanning (near line 79).

Remove elsewhere:
- the TruffleHog install in `Dockerfile` (line 82);
- the check in `.github/workflows/docker-publish.yml` (line 89);
- the `python311-trufflehog` entry in `tests/docker_tests/base.py`;
- the TruffleHog tests in `tests/docker_tests/test_security.py`, and the file itself if nothing is left in it;
- `tests/sample_files/with_secret.py`, if nothing else uses it;
- the TruffleHog tests in `tests/unit/test_linter_execution.py` and `tests/unit/test_adapter_inventory.py`, including the `.security` exception in `test_every_non_security_selector_dispatches_to_its_first_candidate`;
- the mentions in `README.md` (line 133), `DOCKER.md` (line 66) and `tests/README.md`.

Add a `CHANGELOG.md` entry saying TruffleHog was removed and why.

Property testing uses Hypothesis. `TASK-15` adds it; if this ticket lands first, add `hypothesis` to `[dependency-groups] dev` and update `uv.lock`. The property matches an old implementation: for any generated directory tree, Taidy behaves the same whether `trufflehog` is available or not. The tree's file names mix `SECURITY_EXTENSIONS` suffixes, `.env*` names, supported extensions and unsupported extensions. The test compares `discover_files_in_directory` output, and the `process_files` result with `execute_batched_command` patched, between `is_command_available` patched to report `trufflehog` present and absent. It fails today, because discovery adds files when `trufflehog` is present.

Out of scope: adding another secret scanner (`TASK-18`); `taidy security` (`TASK-14`).

## Acceptance Criteria

- [ ] A Hypothesis test in `tests/unit` generates directory trees, as the description says, and shows that `discover_files_in_directory` and `process_files` give the same files, groups, commands and result whether `is_command_available` reports `trufflehog` present or absent. It fails on the current code.
- [ ] `git grep -i -e trufflehog -e SECURITY_EXTENSIONS -- ':!chitty' ':!CHANGELOG.md'` prints nothing, and `CHANGELOG.md` records the removal and the reason.
- [ ] `make test`, `make typecheck` and `make check` pass, and the review note quotes `make test-docker` passing.

## Notes

Suggestion origin: echonomicon

Confirmed 2026-11-22: `_get_trufflehog_command` (`taidy/cli.py:648`) passes no `--no-verification` and no `--results` filter, so trufflehog verifies by default: it sends candidate strings to each detector vendor API (here Lob). Git mode uses `--max-depth=1`, which explains why a checkout only flags lines touched by the latest commit while an extracted archive (filesystem mode) scans everything.

Repurposed 2026-11-22 from pinning a newer TruffleHog to removing it; earlier notes describe the old plan.

## History

- 2026-11-22T11:05:03Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:03Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:42Z jolly-maroon-jay: changed labels, notes
- 2026-11-22T11:15:15Z jolly-maroon-jay: changed title, description, acceptance criteria
- 2026-11-22T11:21:50Z jolly-maroon-jay: changed title, description, acceptance criteria
- 2026-11-22T11:21:56Z jolly-maroon-jay: changed notes
- 2026-11-22T11:22:20Z jolly-maroon-jay backlog → cold-read
