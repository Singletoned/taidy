---
title: TOML formatter panics on a valid file with trailing comments
status: dropped
created: 2026-12-04
provisional: true
---

## Description

Running `taidy chitty.toml` on shelfpath's `chitty.toml` (as written by `chitty init` 0.7.1) panics inside taplo: "panicked at taplo/crates/taplo/src/formatter/mod.rs:684:25: assertion failed: entry.comment.is_none()". That made `make check` fail on main and would have stopped `chitty run` from landing any ticket. The trigger needs context: removing only line 13, `work_model = "openai-codex/gpt-6-luna" # default for work sessions when the command has no model`, avoids it, and small cut-down files did not reproduce it. A repro copy is the pre-fix shelfpath `chitty.toml` at commit 4de8572. Suggested: catch formatter panics per file and report the file instead of aborting the whole run, and upgrade or patch taplo.

## Notes

### 2026-12-04T22:37:08Z jolly-zinc-zander

Suggestion origin: /private/tmp/claude-501/-Users-singletoned-src-singletoned-shelfpath/64be156a-e0ed-4ec6-b47f-c0cb3c01f304/scratchpad/toml

## Summary

Duplicate of TASK-34 (taplo panic), which becomes the ticket to replace taplo with tombi.

## History

- 2026-12-04T22:37:08Z jolly-zinc-zander → backlog
- 2026-12-04T22:37:08Z jolly-zinc-zander: changed notes
- 2026-12-04T22:47:49Z jolly-zinc-zander: changed summary
- 2026-12-04T22:47:49Z jolly-zinc-zander backlog → dropped
