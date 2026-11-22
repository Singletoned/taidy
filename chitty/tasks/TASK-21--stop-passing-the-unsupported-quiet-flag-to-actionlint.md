---
title: Stop passing the unsupported -quiet flag to actionlint
status: doing
labels:
  - reliability
created: 2026-11-22
---

## Description

The GitHub Actions workflow adapter runs `actionlint -quiet FILES` (`taidy/cli.py:981`). actionlint has no `-quiet` flag: neither v1.6.26, which the `Dockerfile` pins, nor v1.7.12 defines it (see `command.go` at those tags). So every run fails with `flag provided but not defined: -quiet`, as seen in make-mate. Run `actionlint FILES` with no extra flags. actionlint prints nothing when a file is clean, so the flag is not needed.

The selector is `.github-workflow`, a `.yml` or `.yaml` file under `.github/workflows` (`process_files`, near line 1453). Its candidates, in priority order, are actionlint, yamllint and prettier (`LINTER_MAP` near line 978, and the manifest near line 1127). Keep that order.

No property test: the command is a fixed constructor with no branching, so a property would restate it. Use example tests that call `LINTER_MAP[".github-workflow"][0].command(files)` directly, picking the candidate by index 0, with one file and with several (including a name with a space).

Minimal valid workflow for the Docker test (actionlint 1.7.12 accepts it): `on: push`, one job with `runs-on: ubuntu-latest` and one step `run: echo hi`.

Out of scope: fixing real problems actionlint reports in this repository's own `.github/workflows/` once it runs (list them in a note instead); other actionlint flags or config; the actionlint version in the `Dockerfile`.

## Acceptance Criteria

- [ ] An example test in `tests/unit/test_adapter_inventory.py` asserts `LINTER_MAP[".github-workflow"][0].command(files) == ("actionlint", files)` for one file and for several files. It fails today because of `-quiet`, and it would also fail if yamllint were moved first.
- [ ] A test in `TestDockerBuild` in `tests/docker_tests/test_docker_build.py` first asserts `command -v actionlint` succeeds in the real image, and that `--dry-run lint` names `actionlint`, so a yamllint fallback cannot satisfy it. It then runs `lint` on the minimal valid workflow at `.github/workflows/ci.yml` and asserts exit 0, with no `flag provided but not defined` in stdout or stderr. It fails against the current code, and the review note quotes `make test-docker` showing it passing.
- [ ] `make test`, `make typecheck` and `make check` pass.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/make-mate

Confirmed 2026-11-22: `taidy/cli.py:981` runs `actionlint -quiet`; local actionlint 1.7.12 `-h` lists no `-quiet`. The Docker image pins actionlint 1.6.26 (`Dockerfile`), so check that version too. The fix also needs selector/fallback characterization in `tests/unit/test_adapter_inventory.py` per `CLAUDE.md`.

## History

- 2026-11-22T11:05:02Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:02Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:40Z jolly-maroon-jay: changed labels, notes
- 2026-11-22T11:22:19Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T11:22:19Z jolly-maroon-jay backlog → cold-read
- 2026-11-22T11:23:38Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T11:23:38Z jolly-maroon-jay cold-read → planning
- 2026-11-22T11:24:31Z jolly-maroon-jay planning → cold-read
- 2026-11-22T11:24:54Z jolly-maroon-jay cold-read → todo
- 2026-11-22T11:28:05Z mellow-zinc-dormouse todo → doing
