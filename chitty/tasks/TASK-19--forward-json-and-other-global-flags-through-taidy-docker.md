---
title: Forward `--json` and other global flags through `taidy docker`
status: done
labels:
  - security
  - epic:TASK-14
depends_on:
  - TASK-21
created: 2026-11-22
---

## Description

`main()` in `taidy/cli.py` strips the global flags `--verbose`, `-q`/`--quiet`, `--json` and `--dry-run` from anywhere in the arguments before it reaches the `docker` branch, and `docker_run` receives only what is left. So `taidy docker --json lint .` runs `taidy lint .` in the container and prints no JSON. `docker_run` also prints its own progress (`Using cached Docker image ...`, `Running taidy in Docker container...`, `Command: ...`, pull and build messages) to stdout, and `docker pull` and `docker build` inherit stdout, so stdout would not be valid JSON even with the flag forwarded. Chitty needs `taidy docker --json security .` (from `TASK-15`) to print JSON.

### Design

- Extract a pure function `split_global_flags(args: list[str]) -> tuple[list[str], list[str]]` in `taidy/cli.py`. It returns the global flags (`--verbose`, `-q`, `--quiet`, `--json`, `--dry-run`) in the order and spelling given, and the remaining arguments in their order. `main` uses it and derives `verbose`, `quiet`, `json_output` and `dry_run` from the flags list, with the same meaning as today (`--json` implies quiet). `-h`, `--help` and `--version` keep their current handling in `main`.
- In the `docker` branch, pass the global flags before the remaining container arguments: `docker_run(global_flags + taidy_args, ...)`. The docker-only flags `--pull-always`, `--build-local` and `--image` stay host-only, as today.
- In `docker_run`, send every message taidy prints to stderr, and run `docker build` and `docker pull` with `stdout=sys.stderr`. Only the container's own stdout reaches taidy's stdout.

If `hypothesis` is not yet in `[dependency-groups] dev` in `pyproject.toml` (`TASK-10` adds it), add it there and run `uv lock`.

Out of scope: forwarding `-h`, `--help` or `--version`; changing which image is used; the `security` command itself (`TASK-15`).

## Acceptance Criteria

- [ ] A Hypothesis property test in `tests/unit/test_global_flags.py` generates argument lists that interleave global flags (any of the five spellings, repeats allowed) with other tokens (drawn from `lint`, `format`, `docker`, `.`, `--image`, `--pull-always`, `--build-local` and paths of letters, digits and `/`). It asserts `split_global_flags` returns exactly the global-flag tokens in input order and exactly the other tokens in input order, so their total length equals the input length. It fails with a `NotImplementedError` stub created first.
- [ ] A Hypothesis property test patches `sys.argv` to `["taidy"]` followed by `docker --image some/image lint .` with each of a generated list of global flags inserted at a generated position, patches `taidy.cli.docker_run` with `return_value=0` (inside the test body, so call state is per example) and calls `main`, catching `SystemExit`. It asserts `docker_run` was called once, that its first positional argument equals the inserted flags in their argv order followed by `["lint", "."]`, and that `custom_image="some/image"`. It fails on today's code, which passes only `["lint", "."]`.
- [ ] A unit test calls `docker_run` with `is_command_available` patched to true and `subprocess.run` patched to return results with explicit `returncode` values (`docker image inspect` 0 when the image is present and 1 when missing; build, pull and run 0), under `contextlib.redirect_stdout` to a `StringIO`, for each of: `build_local=True`; image present; image missing (pulled); `pull_always=True` with the image present; and image present with the final `docker run` raising `KeyboardInterrupt` (returns 130). In each case it asserts the captured stdout is empty, that every `docker build` or `docker pull` call received `stdout=sys.stderr`, and that the final `docker run` call did not redirect stdout. It fails on today's code.
- [ ] A Docker test in `TestDockerBuild` (`tests/docker_tests/test_docker_build.py`) runs `[sys.executable, "-m", "taidy", "docker", "--image", IMAGE_TAG, "--json", "unknown.flibble"]` with `cwd` set to a temporary workspace containing `unknown.flibble` and `PYTHONPATH` set to `PROJECT_ROOT`. It asserts exit 0 and that `json.loads(stdout)["not_checked"] == ["unknown.flibble: no adapter for both"]`. It fails on today's code, and the review note quotes `make test-docker` passing.
- [ ] `make test`, `make typecheck` and `make check` pass.

## Plan

Add property and Docker regression coverage, verify failures, then split and forward global flags and route host Docker output to stderr. Run formatting and required checks.

## Notes

Implementation was started but remains unfinished; dependency installation added Hypothesis. No regression tests or required verification have been run.

The property tests and Docker stdout unit test fail against the original implementation (with the required split stub); they pass after the fix. Docker integration regression remains to be verified.

The Docker JSON regression failed against the original code with JSONDecodeError before restoring the fix.

Regression tests failed before the fix: split stub raised NotImplementedError, forwarding and host stdout unit tests failed, and the Docker JSON test raised JSONDecodeError. make test-docker passes 30 tests after the fix. make format also reformatted chitty.toml; that out-of-scope formatting was reverted.

Reviewed: All criteria verified; prior implementation notes record the pre-fix failures.
1: pass - make test: test_split OK; prior note records NotImplementedError with stub.
2: pass - make test: test_docker_forwarding OK; prior note records failure before fix.
3: pass - make test: test_docker_stdout OK in all five cases; prior note records failure before fix.
4: pass - make test-docker: Ran 31 tests, OK, including test_docker_json_stdout; prior note records JSONDecodeError before fix.
5: pass - make test, make typecheck and make check exited 0; typecheck printed Success: no issues found, and check printed All checks passed.

## Summary

Forward global flags into Docker and keep host progress on stderr. Added Hypothesis properties, host-output cases and Docker JSON regression. Verified make test, make typecheck, make check and make test-docker (30 tests). All regressions failed before the fix.

## History

- 2026-11-22T10:01:29Z jolly-maroon-jay → backlog
- 2026-11-22T13:27:52Z jolly-maroon-jay: changed dependencies, description, acceptance criteria
- 2026-11-22T13:27:52Z jolly-maroon-jay backlog → planning
- 2026-11-22T13:28:06Z jolly-maroon-jay planning → cold-read
- 2026-11-22T13:29:02Z jolly-maroon-jay: changed acceptance criteria
- 2026-11-22T13:29:02Z jolly-maroon-jay cold-read → planning
- 2026-11-22T13:29:03Z jolly-maroon-jay planning → todo
- 2026-11-22T16:42:50Z kind-amber-newt todo → doing
- 2026-11-22T16:43:28Z kind-amber-newt: wrote the plan
- 2026-11-22T16:43:39Z kind-amber-newt: changed notes
- 2026-11-22T16:45:03Z kind-amber-newt: changed notes
- 2026-11-22T16:45:24Z kind-amber-newt: changed notes
- 2026-11-22T16:47:20Z kind-amber-newt: changed notes
- 2026-11-22T16:47:21Z kind-amber-newt: changed summary
- 2026-11-22T16:47:22Z kind-amber-newt doing → review
- 2026-11-22T16:49:47Z mellow-white-yellowhammer: changed notes
- 2026-11-22T16:49:47Z mellow-white-yellowhammer review → done
