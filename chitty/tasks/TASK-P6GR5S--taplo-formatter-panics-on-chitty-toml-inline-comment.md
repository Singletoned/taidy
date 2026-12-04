---
title: taplo formatter panics on chitty.toml inline comment
status: dropped
created: 2026-12-04
provisional: true
---

## Description

taidy 0.1.2 panics with 'RuntimeError: unreachable' in taplo::formatter::add_entries when formatting shelfpath's chitty.toml. Minimal trigger: the line 'review_model = "openai-codex/gpt-6.1-terra" # default for review sessions when the command has no model' (a key with an inline comment), in a file where the previous line is also a key preceded by a '# ...' comment line. Removing that inline comment makes taidy pass. Effect: 'make check' (which runs 'taidy .') failed on every branch, blocking all ticket reviews. Expected: format or leave the file, never panic; on a formatter crash, name the file.

## Notes

### 2026-12-04T22:37:09Z jolly-zinc-zander

Suggestion origin: shelfpath

## Summary

Duplicate of TASK-34 (taplo panic), which becomes the ticket to replace taplo with tombi.

## History

- 2026-12-04T22:37:09Z jolly-zinc-zander → backlog
- 2026-12-04T22:37:09Z jolly-zinc-zander: changed notes
- 2026-12-04T22:47:50Z jolly-zinc-zander: changed summary
- 2026-12-04T22:47:50Z jolly-zinc-zander backlog → dropped
