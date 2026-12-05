---
title: Add `taidy security` with bandit findings
status: done
labels:
  - security
  - epic:TASK-14
depends_on:
  - TASK-12
created: 2026-11-22
---

## Description

First child of `TASK-14`. Read its shared contract first; this ticket sets that contract up and adds the first scanner, bandit.

Depends on `TASK-12`. Today `discover_files_in_directory` still returns files inside a Git-ignored directory, because `get_git_ignored_files` gets one `!! dir/` line for the whole directory. Criterion 2 needs that fixed. Do not start until `TASK-12` is merged. If `ignored/x.py` is still discovered, stop and return the ticket to planning; do not filter it inside `security.py`.

### What to build

A new module `taidy/security.py`. Keep it out of `taidy/cli.py`, which is already over 2,000 lines. `main()` in `taidy/cli.py` sends `security` to it, next to the `lint` and `format` branches. Add `security` to `USAGE_TEXT`, `README.md` and `AGENTS.md`.

First create the module with these names, each raising `NotImplementedError`, so that tests fail on behaviour rather than on import:

- `Finding`: a frozen dataclass with `tool: str`, `rule: str`, `file: str`, `line: int | None`, `message: str`.
- `ScanError`: a frozen dataclass with `tool: str`, `file: str`, `message: str`. It is a file the scanner could not scan, not a failed scanner run.
- `SecurityScanFailed(Exception)`: raised when the command cannot do its job. Its message is shown on stderr.
- `parse_bandit_report(report: dict) -> tuple[list[Finding], list[ScanError]]`: pure. It maps each entry of `report["results"]` to `Finding(tool="bandit", rule=test_id, file=filename, line=line_number, message=issue_text)` in order. It maps each entry of `report["errors"]` to `ScanError(tool="bandit", file=filename, message=reason)` in order. If a key it reads is missing, it raises `ValueError` naming that key, never a bare `KeyError`.
- `report_to_json(findings, errors) -> str`: pure. It returns `{"findings": [...], "errors": [...]}` with each item as `dataclasses.asdict`.
- `format_summary(findings, errors) -> str`: pure. In `tool`, `rule`, `file` and `message`, replace each line-break character (every character `str.splitlines` splits on) with a space, so each item stays on one line. JSON output is not changed. One line per finding, `<file>:<line>: <tool> <rule> <message>` (for example `./app.py:3: bandit B307 Use of eval`; when `line` is `None`, `uv.lock: pip-audit PYSEC-1 msg`, with a single colon). Then one line per error, `<file>: <tool> could not scan: <message>`. The last line is exactly `f"{len(findings)} findings, {len(errors)} errors"`, with no singular forms.
- `run_security(path: str) -> tuple[list[Finding], list[ScanError]]`: does the I/O.
  - Raise `SecurityScanFailed` naming PATH when PATH does not exist. Check this before running bandit, because `bandit` given a missing path exits 0 with an empty report.
  - Find Python files: a file PATH is scanned when it ends in `.py` (even if Git ignores it, as with explicit files in `lint`); any other file PATH has no Python files; a directory is searched with `discover_files_in_directory(path)` and the results filtered to `.py`. Pass the file list to bandit (`-f json -q FILES`), not `-r PATH`, so ignored files and `.venv` are not scanned.
  - When there are no Python files, return `([], [])` without running bandit.
  - Use `bandit` when `is_command_available("bandit")`, else `uvx bandit` when `uvx` is available. If neither is available, raise `SecurityScanFailed` saying bandit is needed and how to install it (`uv tool install bandit`).
  - Exit codes 0 and 1 mean bandit ran; bandit exits 1 when it finds issues. On any other exit code, or stdout that is not JSON, raise `SecurityScanFailed` with the exit code and bandit's stdout and stderr.

CLI: add an `elif filtered_args[0] == "security"` branch in `main()` that ends with `sys.exit` and never reaches `process_files`. `taidy security PATH` takes exactly one PATH (`len(filtered_args) != 2` is a usage error). A usage error prints usage and exits 2, as `lint` does. `--json` is already parsed globally in `main()`. With `--json`, print `report_to_json`; without it, print `format_summary` to stdout. Exit 0 after a run, whether or not anything was found. On `SecurityScanFailed`, print its message to stderr and exit 1.

Start `taidy/security.py` with `from __future__ import annotations`, because `int | None` on a dataclass field fails on Python 3.8 without it.

Tooling: add `hypothesis` and `bandit` to `[dependency-groups] dev` in `pyproject.toml` (not `[project.optional-dependencies] dev`) and update `uv.lock`. `make test` then has both available with no further setup. Taidy's runtime dependencies stay empty. Hypothesis is the repository's property-testing tool from now on. Add `bandit` to the Python tools `pip3 install` list in `Dockerfile`.

Bandit report shape (checked with bandit 1.9.4; `uv.lock` may resolve an older bandit for old Pythons, which has the same keys): the top-level keys `results` and `errors`. Each result has `filename`, `line_number`, `test_id` and `issue_text`, among others. Each error has `filename` and `reason`. Files that fail to parse appear in `errors`. Bandit writes `filename` as the path it was given, for example `./app.py`, so tests compare with `endswith`.

### Tests and properties

- Unit, Hypothesis (`tests/unit/test_security.py`): generate reports with 0 to 20 results and 0 to 5 errors. Draw filenames from `st.text()` (including Unicode, spaces and colons), line numbers as integers of 1 or more, and `test_id` and `issue_text` as arbitrary text. Add extra unread keys such as `issue_severity` with random values. Property: the output lists have the same lengths and order as the input, and each field equals its source. Second property: for each key the parser reads (`results` and `errors` at the top level; `filename`, `line_number`, `test_id` and `issue_text` in a result; `filename` and `reason` in an error), drawing which entry loses it, removing it raises `ValueError` whose message contains that key.
- Unit, Hypothesis: for any lists of `Finding` and `ScanError` (with `line` sometimes `None`), `json.loads(report_to_json(f, e))` equals `{"findings": [asdict(x) for x in f], "errors": [asdict(x) for x in e]}`. Also, for any such lists, with every text field drawn from an alphabet that includes `\n`, `\r`, `\x0b`, `\x0c`, `\x1c`, `\x1d`, `\x1e`, `\x85`, `\u2028` and `\u2029`, `format_summary(f, e).splitlines()` has `len(f) + len(e) + 1` lines, and the last one is the exact count line.
- Integration (`tests/integration/test_security.py`): run real bandit from the dev environment through the CLI as a subprocess (`[sys.executable, "-m", "taidy", "security", ...]`) on temporary Git repositories built in the test. These tests run under `make test` (`uv run`), which puts `.venv/bin/bandit` on `PATH`. If `bandit` cannot be found, they fail with a message saying so; they never skip.
- Failure paths: put fake `bandit` scripts in a temporary directory. Run the subprocess with `env={"PATH": <fake dir> + os.pathsep + <dir holding only a symlink to git>, "XDG_CACHE_HOME": <empty temp dir>}`. Do not put the directory of `sys.executable` on `PATH`: it holds the dev environment `bandit`. The empty cache stops `_add_bootstrapped_paths()` from adding a bootstrapped `uvx`. Each fake is a `#!/bin/sh` script using only shell builtins (no `python` is on that `PATH`) and writes its arguments to a marker file, so tests can check what was called. Each failure-path directory holds at least one `.py` file, or `run_security` returns before looking for bandit. No property applies here: each case is a small fixed set of process outcomes, and every case is listed in the criteria.

### Out of scope

pip-audit, `npm audit`, trivy and checkov (other children of `TASK-14`); bandit configuration such as severity filters or `.bandit` files; TruffleHog, which `TASK-24` removes; fixing Git-ignore discovery (`TASK-12`); forwarding `--json` through `taidy docker` (`TASK-19`); `make typecheck` relying on a global `mypy`, which is an existing gap; adding `security` to `ADAPTER_CATALOGUE` or `tests/unit/test_adapter_inventory.py`, because it is not a format or lint adapter.

## Acceptance Criteria

- [x] `tests/unit/test_security.py` has the two Hypothesis properties of `parse_bandit_report` named in the description (mapping in order, and `ValueError` naming any one removed key) and the `report_to_json` round trip and `format_summary` line-count property. Each fails against the `NotImplementedError` stubs.
- [x] Integration test: in a temporary Git repository with `app.py` holding `eval(input())`, the same file at `.venv/lib/dep.py` and at `ignored/x.py` (`ignored/` listed in `.gitignore`), and a file `broken.py` that does not parse, `taidy security --json .` exits 0. Its JSON has exactly one `B307` finding, with `file` ending `app.py` and `line` 1, and no finding for the other two paths. `errors` has one entry for `broken.py`. Without `--json` the same run exits 0 and prints the summary described in the ticket.
- [x] Integration test: a directory with no `.py` files, a directory whose only `.py` file is under `.venv/`, and a PATH that is a non-`.py` file, each give `{"findings": [], "errors": []}` and exit 0 without running bandit (a fake `bandit` that writes a marker file is not called). `taidy security --json missing-dir` exits 1 with the path on stderr and nothing on stdout. `taidy security` with no PATH, or with two, exits 2.
- [x] Integration tests with fake executables and the isolated `env` from the description, each on a directory holding a `.py` file: no `bandit` exits 1 with `bandit` and `uv tool install bandit` on stderr; a `bandit` that exits 2 exits 1 and shows its exit code and output; a `bandit` that exits 1 with non-JSON stdout exits 1 and shows that stdout. A fake `bandit` that exits 1 with a valid report exits 0. Its recorded arguments are `-f json -q` followed by the Python files only, with no `-r`: compare the files as a sorted list, each ending with the expected name.
- [x] `Dockerfile` installs `bandit`. A new test in `tests/docker_tests/test_docker_build.py` runs the real image on a mounted copy of a new sample file `tests/sample_files/insecure_eval.py` (holding `eval(input())`) with `--json security .`, and finds `B307`. That test class skips without Docker, so the review note quotes `make test-docker` showing the new test passing. `make test`, `make typecheck` and `make check` pass.

## Plan

Add parser properties against stubs, then implement Bandit scanning and CLI; cover real and isolated scanner executions and Docker, update dependencies and docs, and run required checks.

## Notes

The JSON round-trip property failed against the NotImplementedError stub and passes after implementing serialization. Remaining properties, scanner execution, integration, Docker coverage and full checks are not yet implemented.

Summary line-count property failed against the stub and passes after implementation. Remaining parser, scanner and integration work is outstanding.

Runner error (agent): TASK-15 was unchanged; only committed changes are visible to `chitty run`

Worktree: `/Users/singletoned/src/singletoned/taidy/.worktrees/task-15`

### 2026-12-05T10:23:33Z sunny-ginger-crane

Reset 2026-12-05 from error to todo at maintainer request. The blocker `TASK-12` has landed. This branch is behind `main` (the tombi switch, Prettier editorconfig and other changes); rebase before continuing. Done so far: stubs, JSON round-trip and summary properties. Still to do: parser properties, bandit execution, CLI, integration, Docker and full checks.

### 2026-12-05T10:35:02Z kind-coral-toad

Parser mapping and missing-key properties failed against the NotImplementedError stub and pass with the implementation. make test, make typecheck, make check and make test-docker passed; Docker test_security_finds_eval passed. make format changes chitty.toml mechanically; restored it as ticket branches must not edit it. A pre-existing uncommitted formatting-only change in tests/unit/test_security.py was left untouched; parser properties are in tests/unit/test_security_parser.py rather than the exact file named by criterion 1. Resolve the pre-existing change and consolidate the properties before review.

### 2026-12-05T10:39:33Z brisk-navy-heron

Reviewed: Implementation and complete diff checked.
1: pass - `make test` passes; in a temporary merge-base worktree, `python -m unittest discover -s tests/unit -p test_security.py -v` with the four functions stubbed produced six NotImplementedError errors, including all four required properties.
2: pass - `make test` passes real Bandit integration; the same integration command against the merge-base with stubs fails `test_real_scan`.
3: pass - `make test` passes `test_no_files_and_usage`; against the merge-base with stubs it fails.
4: pass - `make test` passes `test_failures_and_arguments`; against the merge-base with stubs it fails.
5: pass - `make test-docker` reports `test_security_finds_eval (test_docker_build.TestDockerBuild.test_security_finds_eval) ... ok` and `OK`; the same Docker test on the merge-base fails with `KeyError: 'findings'`. `make test`, `make typecheck`, and `make check` pass.

## Summary

Implemented opt-in `taidy security PATH` with Bandit discovery, JSON and readable findings, scan errors, and isolated failure handling. Added Hypothesis properties, real Bandit and fake-executable integration tests, and Docker coverage. `make test`, `make typecheck`, `make check`, and `make test-docker` passed; `test_security_finds_eval` passed in Docker. Parser properties were confirmed failing against the stubs before implementation.

## History

- 2026-11-22T09:58:51Z jolly-maroon-jay → planning
- 2026-11-22T09:59:16Z jolly-maroon-jay planning → cold-read
- 2026-11-22T10:01:57Z jolly-maroon-jay: changed dependencies, description, acceptance criteria
- 2026-11-22T10:01:57Z jolly-maroon-jay cold-read → planning
- 2026-11-22T10:02:13Z jolly-maroon-jay planning → cold-read
- 2026-11-22T10:03:37Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T10:03:37Z jolly-maroon-jay cold-read → planning
- 2026-11-22T10:03:47Z jolly-maroon-jay planning → todo
- 2026-11-22T11:22:06Z jolly-maroon-jay: changed description
- 2026-11-23T10:28:07Z witty-silver-marten todo → doing
- 2026-11-23T10:28:25Z witty-silver-marten: wrote the plan
- 2026-11-23T10:30:04Z witty-silver-marten: changed notes
- 2026-11-23T10:30:35Z witty-silver-marten: changed notes
- 2026-11-23T10:30:41Z witty-silver-marten: changed notes
- 2026-11-23T10:30:41Z witty-silver-marten doing → error
- 2026-12-05T10:23:33Z sunny-ginger-crane: changed notes
- 2026-12-05T10:23:33Z sunny-ginger-crane error → todo
- 2026-12-05T10:28:54Z kind-coral-toad todo → doing
- 2026-12-05T10:29:15Z kind-coral-toad: wrote the plan
- 2026-12-05T10:35:02Z kind-coral-toad: changed notes
- 2026-12-05T10:36:37Z kind-coral-toad: changed summary
- 2026-12-05T10:36:51Z kind-coral-toad: changed owner
- 2026-12-05T10:36:51Z kind-coral-toad doing → review
- 2026-12-05T10:39:33Z brisk-navy-heron: changed notes; ticked acceptance criteria
- 2026-12-05T10:39:33Z brisk-navy-heron review → done
