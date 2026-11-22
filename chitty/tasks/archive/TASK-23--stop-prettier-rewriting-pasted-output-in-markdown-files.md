---
title: Stop prettier rewriting pasted output in Markdown files
status: backlog
created: 2026-11-22
---

## Description

Seen from `echonomicon`. `taidy .` formats `.md` with `prettier`. Ticket files under `chitty/tasks/` hold notes with pasted command output, and `prettier` strips its indentation, for example `  Using cached ad detection: ...` loses its two leading spaces, because unfenced lines are paragraph text in Markdown. So every `mate check` rewrites other agents' tickets, and an agent must either commit someone else's changes or restore them by hand.

It cannot reliably tell pasted output from prose, since to Markdown both are paragraph text. Only fenced blocks are safe, and those `prettier` already leaves alone. Options:

1. Skip files that another tool owns and rewrites, such as `chitty/` task files, either by default or through an ignore file.
2. Honour `.prettierignore`, if it does not already, and say so in the docs, so that a project can list `chitty/`. Worth checking whether `prettier` already skips explicitly passed files listed there.
3. Leave it, and have the authors fence pasted output instead.
   Option 1 or 2 fixes it for any project. Option 3 relies on every agent writing fences.

## Notes

Suggestion origin: echonomicon

## Summary

Duplicate of `TASK-11`; details merged into its notes.

## History

- 2026-11-22T11:05:03Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:03Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:14Z jolly-maroon-jay: changed summary
- 2026-11-22T11:06:14Z jolly-maroon-jay backlog → archived
