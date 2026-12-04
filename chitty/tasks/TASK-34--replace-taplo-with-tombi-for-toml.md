---
title: Replace taplo with tombi for TOML
status: done
labels:
  - formatting
created: 2026-12-04
moved_from: TASK-FV8KS8
---

## Description

Taplo is no longer maintained, and the npm/wasm `taplo` 0.9.0 panics on valid TOML: a key line with a long trailing comment, in a file where an earlier key has a comment line above it. This 4-line file reproduces it with `taplo format m.toml`:

```toml
[a]
# comment
work_model = "x"
review_model = "openai-codex/gpt-6.1-terra" # default for review sessions when the command has no model
```

Four projects hit this through `chitty.toml`, and `make check` failed repo-wide each time. `tombi` 1.11.4 formats the file cleanly (it pads the comment to two spaces).

Replace `taplo` with `tombi` for `.toml` files:

- Lint: `tombi lint <files>`. Format: `tombi format <files>`. Both exit 1 on invalid TOML (checked with `a = `).
- Candidate order: `tombi` on `PATH`, then `uvx tombi` as the transient fallback (`tombi` is on PyPI). Follow the existing `uvx ruff` pattern in `LINTER_MAP` and `FORMATTER_MAP` (`runner="uvx"`).
- Accept `tombi`'s default schema behaviour (decided 2026-12-04). For known files such as `pyproject.toml` it reorders tables and sorts some arrays, for example `keywords`. Expect `make format` to rewrite this repo's `pyproject.toml`; commit that change.

Places that name `taplo` today: `taidy/cli.py` (help text near line 74, `LINTER_MAP` and `FORMATTER_MAP` `.toml` entries, `_ADAPTER_MANIFEST_ENTRIES`, the `RUST_LOG` special case in `execute_batched_command`, and the install hint in `get_tool_suggestions`), `Dockerfile` (install `tombi` by adding it to the existing `pip3 install --target=/opt/python-tools` list; remove `cargo install taplo-cli` and the `COPY` of `taplo`, keeping `cargo install just`), `RELEASE_READINESS_PLAN.md`, `.github/workflows/docker-publish.yml`, `README.md`, `DOCKER.md`, `tests/unit/test_adapter_inventory.py` and `tests/unit/test_linter_execution.py` (`test_execute_batched_command_taplo_environment`, which goes once the special case does).

Out of scope: checking TOML formatting in lint mode (today's lint only validates, and stays that way); per-file crash isolation for other tools.

Property testing: none; this swaps a fixed command for an external process, and the behaviour is pinned by the fixed examples below.

## Acceptance Criteria

- [x] New test `tests/unit/test_adapter_inventory.py::TestAdapterInventory::test_toml_prefers_path_then_uses_uvx`, modelled on `test_python_prefers_path_then_uses_uvx`, shows `.toml` lint and format use `tombi` when it is on `PATH`, and otherwise call `execute_batched_command` with `("uvx", ("tombi", "lint"))` and `("uvx", ("tombi", "format"))` and report `tools_used == ["uvx"]`. The `.toml` entry in `ADAPTER_INVENTORY` reads `(("tombi", "uvx"), ("tombi", "uvx"), "supported", "suggestion-only")`, and in `_ADAPTER_MANIFEST_ENTRIES` reads `(".toml", ("tombi",), "supported", "curated")`.
- [x] New Docker test `tests/docker_tests/test_toml.py::TestToml::test_format_trailing_comment_file` formats the 4-line file from the description with `taidy format`: exit code 0, `tombi` in `tools_used`, and the file afterwards has two spaces before `# default`. Regression tests: `tests/docker_tests/test_docker_build.py::TestDockerBuild::test_docker_image_contains_manifest_tools`.
- [x] `git grep -i taplo -- ':!chitty' ':!CHANGELOG.md'` prints nothing, and `CHANGELOG.md` records the switch to `tombi`.

## Plan

Replace the TOML adapter with PATH-first tombi and uvx fallback, update the container and documentation, and add inventory and Docker regression coverage. Run the new tests against the old implementation, then format and run project checks.

## Notes

### 2026-12-04T23:16:36Z intrepid-fawn-raven

The new TOML candidate test failed in both modes against the original adapter, then passed after the replacement.

### 2026-12-04T23:20:05Z intrepid-fawn-raven

The Docker trailing-comment test also failed against the original adapter (no tombi tool selected), then passed with the replacement. Repository formatting rewrote chitty.toml; restored it unchanged as required.

### 2026-12-04T23:24:59Z kind-pearl-badger

Reviewed: TOML adapter replacement and full diff verified.
1: pass - `python -m unittest tests.unit.test_adapter_inventory` passed; new test against merge-base with test patch failed for lint and format with `[] != ["tombi"]`.
2: pass - `make test-docker` passed all 32 tests including the trailing-comment and manifest tests; trailing-comment test against merge-base with test patch failed because `tombi` was absent from `tools_used`.
3: pass - `git grep -i taplo -- ':!chitty' ':!CHANGELOG.md'` produced no output; changelog records the switch.

## Summary

Replaced Taplo with PATH-first Tombi and uvx fallback, updated the Docker image and documentation, and added adapter and trailing-comment regression tests. make check, make typecheck, and make test-docker passed; both new tests failed against the original adapter.

## History

- 2026-12-04T22:37:05Z jolly-zinc-zander → backlog
- 2026-12-04T22:37:06Z jolly-zinc-zander: changed notes
- 2026-12-04T22:53:37Z jolly-zinc-zander: replaced notes; changed title, labels, description
- 2026-12-04T22:53:37Z jolly-zinc-zander backlog → planning
- 2026-12-04T22:53:50Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:53:51Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:53:51Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:53:52Z jolly-zinc-zander planning → cold-read
- 2026-12-04T22:56:35Z jolly-zinc-zander: changed description, acceptance criteria
- 2026-12-04T22:56:35Z jolly-zinc-zander cold-read → planning
- 2026-12-04T22:56:36Z jolly-zinc-zander planning → todo
- 2026-12-04T22:58:24Z jolly-zinc-zander: renumbered from TASK-FV8KS8
- 2026-12-04T23:14:28Z intrepid-fawn-raven todo → doing
- 2026-12-04T23:15:33Z intrepid-fawn-raven: wrote the plan
- 2026-12-04T23:16:36Z intrepid-fawn-raven: changed notes
- 2026-12-04T23:20:05Z intrepid-fawn-raven: changed notes
- 2026-12-04T23:20:35Z intrepid-fawn-raven: changed summary
- 2026-12-04T23:21:03Z intrepid-fawn-raven: changed owner
- 2026-12-04T23:21:03Z intrepid-fawn-raven doing → review
- 2026-12-04T23:24:59Z kind-pearl-badger: changed notes; ticked acceptance criteria
- 2026-12-04T23:24:59Z kind-pearl-badger review → done
