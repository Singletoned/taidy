---
title: Stop passing the unsupported -quiet flag to actionlint
status: backlog
labels:
  - reliability
created: 2026-11-22
---

## Description

Running taidy on .github/workflows/ci.yml and .github/workflows/release.yml in make-mate produces actionlint 1.7.12 errors: flag provided but not defined: -quiet. Running actionlint directly on the same files passes. Remove the unsupported flag from the GitHub Actions workflow adapter and add coverage for the command arguments.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/make-mate

Confirmed 2026-11-22: `taidy/cli.py:981` runs `actionlint -quiet`; local actionlint 1.7.12 `-h` lists no `-quiet`. The Docker image pins actionlint 1.6.26 (`Dockerfile`), so check that version too. The fix also needs selector/fallback characterization in `tests/unit/test_adapter_inventory.py` per `CLAUDE.md`.

## History

- 2026-11-22T11:05:02Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:02Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:40Z jolly-maroon-jay: changed labels, notes
