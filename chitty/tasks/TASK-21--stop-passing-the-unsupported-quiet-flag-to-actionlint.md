---
title: Stop passing the unsupported -quiet flag to actionlint
status: backlog
created: 2026-11-22
---

## Description

Running taidy on .github/workflows/ci.yml and .github/workflows/release.yml in make-mate produces actionlint 1.7.12 errors: flag provided but not defined: -quiet. Running actionlint directly on the same files passes. Remove the unsupported flag from the GitHub Actions workflow adapter and add coverage for the command arguments.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/make-mate

## History

- 2026-11-22T11:05:02Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:02Z jolly-maroon-jay: changed notes
