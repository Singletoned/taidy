---
title: Remove TruffleHog
status: doing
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
- the help text that lists security scanning (near line 79);
- `input_directories` and its comment in `process_files` (near line 1402), used only by `use_security_adapter`.

Remove elsewhere:

- the TruffleHog install block in `Dockerfile` (lines 81-84, including its comment and `|| echo` fallback);
- the check in `.github/workflows/docker-publish.yml` (line 89);
- the `python311-trufflehog` entry in `tests/docker_tests/base.py`;
- the TruffleHog tests in `tests/docker_tests/test_security.py`, and the file itself if nothing is left in it;
- `tests/sample_files/with_secret.py`, if nothing else uses it;
- the TruffleHog tests in `tests/unit/test_linter_execution.py` and `tests/unit/test_adapter_inventory.py`, the `.security` entry in `ADAPTER_INVENTORY` (line 102), the `.security` exception in `test_every_non_security_selector_dispatches_to_its_first_candidate` (rename it to drop `non_security`), `test_security_selector_dispatches_for_a_single_directory`, and the `_get_trufflehog_command` import in `test_linter_execution.py`;
- the mentions in `README.md` (lines 133-134), `DOCKER.md` (line 66) and `tests/README.md`.

Add a `CHANGELOG.md` entry saying TruffleHog was removed and why.

Property testing uses Hypothesis, with `@given` inside `unittest.TestCase` and `@settings(deadline=None)` and a modest `max_examples`, because each example writes files. `TASK-15` adds Hypothesis; if this ticket lands first, add `hypothesis` to `[dependency-groups] dev` and update `uv.lock`.

The property matches an old implementation: Taidy behaves the same whether `trufflehog` is available or not.

- Generate directory trees. Create each one in a fresh `tempfile.TemporaryDirectory()` outside any Git checkout, inside the `@given` body.
- Draw file names from a mix of supported extensions (such as `.py` and `.md`), unsupported ones (`.txt`, `.xml`, `.sql`, `.log`), and `.env.local`-style names. The bare name `.env` is already skipped by discovery today. Some examples must hold only unsupported names.
- Patch `taidy.cli.is_command_available` to return `True` for every command, except that `trufflehog` is present in one run and absent in the other. Do not touch `_command_availability_cache`.
- Patch `taidy.cli.execute_batched_command` with `return_value=0`.
- Compare, between the two runs:
  - `discover_files_in_directory(d)`;
  - for each of `Mode.LINT`, `Mode.FORMAT` and `Mode.BOTH`, `process_files([d], mode).to_dict()`;
  - `execute_batched_command.call_args_list`.
- It fails today: a tree of `a.txt` and `b.xml` is discovered and sent to trufflehog only when it is present.

Add one example test for the path that skips discovery. Patch `discover_files_in_directory` to return `[".env.local", "x.sql", "x.txt"]` for a single directory input, with `os.path.isdir` and `os.path.exists` patched and only `trufflehog` available, and call `process_files(["fixture-directory"], Mode.LINT)`. Assert that `trufflehog` is not in `tools_used`, that `execute_batched_command` is not called, and that `result.not_checked == [".env.local: no adapter for lint", "x.sql: no adapter for lint", "x.txt: no adapter for lint"]`. It fails today; `test_security_selector_dispatches_for_a_single_directory` shows today's behaviour.

Out of scope: adding another secret scanner (`TASK-18`); `taidy security` (`TASK-14`).

## Acceptance Criteria

- [ ] The Hypothesis equivalence test and the single-directory example test from the description exist in `tests/unit`. Both fail on the current code.
- [ ] `git grep -i -e trufflehog -e SECURITY_EXTENSIONS -e input_directories -- ':!chitty' ':!CHANGELOG.md'` prints nothing. The help text and `README.md` no longer mention security scanning. `CHANGELOG.md` records the removal and the reason.
- [ ] `make test`, `make typecheck` and `make check` pass.
- [ ] The review note quotes `make test-docker` passing.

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
- 2026-11-22T11:24:11Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T11:24:11Z jolly-maroon-jay cold-read → planning
- 2026-11-22T11:24:31Z jolly-maroon-jay planning → cold-read
- 2026-11-22T11:25:09Z jolly-maroon-jay: changed description
- 2026-11-22T11:25:09Z jolly-maroon-jay cold-read → todo
- 2026-11-22T11:29:09Z witty-lilac-vole todo → doing
