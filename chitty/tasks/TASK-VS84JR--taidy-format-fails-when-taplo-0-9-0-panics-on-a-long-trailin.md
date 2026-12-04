---
title: taidy format fails when taplo 0.9.0 panics on a long trailing TOML comment
status: dropped
created: 2026-12-04
provisional: true
---

## Description

In echonomicon, every test run and ticket check failed because 'mate format' ('taidy .') exited 2: taplo 0.9.0 panicked at formatter/mod.rs:684 (assertion entry.comment.is_none) on chitty.toml. Trigger: a key line with a long trailing comment, 'work_model = "openai-codex/gpt-6.1-terra" # default for work sessions; luna (23-24 Nov) skipped tests and misread tickets as blocked'. Shortening the comment, or moving it to its own line, stops the panic (checked with 'taplo fmt --check'). The panic output named no file, so it took a search to find the culprit. Suggestions: when taplo panics, report which file it was formatting; consider a newer taplo or a workaround; and maybe report the bug upstream to taplo.

## Notes

### 2026-12-04T22:37:07Z jolly-zinc-zander

Suggestion origin: echonomicon

## Summary

Duplicate of TASK-34 (taplo panic), which becomes the ticket to replace taplo with tombi.

## History

- 2026-12-04T22:37:06Z jolly-zinc-zander → backlog
- 2026-12-04T22:37:07Z jolly-zinc-zander: changed notes
- 2026-12-04T22:47:48Z jolly-zinc-zander: changed summary
- 2026-12-04T22:47:48Z jolly-zinc-zander backlog → dropped
