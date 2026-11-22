---
title: Report leftover Git conflict markers
status: backlog
created: 2026-11-22
---

## Description

A merge in Chitty committed a lone `<<<<<<< HEAD` line to `README.md` (`defcbf3`). Formatting and linting passed, so nobody noticed. Since `taidy` already touches every file, it could fail (not fix) on any line starting with `<<<<<<< `, `>>>>>>> `, `||||||| ` or exactly `=======`, and print `file:line`. A Markdown setext heading underline can be exactly `=======`, so check whether that needs an exception (Chitty's `main` has none). Chitty is adding the same check to its own `make check` in the meantime (TASK-205).

## Notes

Suggestion origin: chitty

## Summary

Duplicate of `TASK-10`; details merged into its notes.

## History

- 2026-11-22T11:05:02Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:02Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:08Z jolly-maroon-jay: changed summary
- 2026-11-22T11:06:09Z jolly-maroon-jay backlog → archived
