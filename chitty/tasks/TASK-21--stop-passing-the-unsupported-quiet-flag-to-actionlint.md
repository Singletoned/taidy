---
title: Stop passing the unsupported -quiet flag to actionlint
status: cold-read
labels:
  - reliability
created: 2026-11-22
---

## Description

The GitHub Actions workflow adapter runs `actionlint -quiet FILES` (`taidy/cli.py:981`). actionlint has no `-quiet` flag: neither v1.6.26, which the `Dockerfile` pins, nor v1.7.12 defines it (see `command.go` at those tags). So every run fails with `flag provided but not defined: -quiet`, as seen in make-mate. Run `actionlint FILES` with no extra flags. actionlint prints nothing when a file is clean, so the flag is not needed.

The selector is `.github-workflow`, a `.yml` or `.yaml` file under `.github/workflows` (`process_files`, near line 1453). Its candidates, in priority order, are actionlint, yamllint and prettier (`LINTER_MAP` near line 978, and the manifest near line 1127). Keep that order.

Property testing uses Hypothesis (`TASK-15` adds it; if this lands first, add `hypothesis` to `[dependency-groups] dev` and update `uv.lock`). Property: for any non-empty list of workflow file paths (generated `.yml`/`.yaml` names under `.github/workflows/`), the first `.github-workflow` lint candidate command is exactly `("actionlint", files)`.

Out of scope: other actionlint flags or config; the actionlint version in the `Dockerfile`.

## Acceptance Criteria

- [ ] A Hypothesis test in `tests/unit/test_adapter_inventory.py` shows that for any generated list of workflow files, the first `.github-workflow` lint command is `("actionlint", files)`. It fails today, because of `-quiet`.
- [ ] A Docker test runs `lint` in the real image on a valid workflow at `.github/workflows/ci.yml` and asserts exit 0, with no `flag provided but not defined` in the output. The review note quotes `make test-docker` showing it passing. It fails against the current code.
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
