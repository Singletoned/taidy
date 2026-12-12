---
title: Evaluate Prettier replacements per file type
status: todo
labels:
  - formatting
  - untestable
  - owner:untestable
created: 2026-12-04
moved_from: TASK-D8H8ZA
---

## Description

We plan to move off Prettier. It changes the meaning of Markdown (see the mdformat ticket), it reads `~/.editorconfig` in Git worktrees, and it needs Node. Taidy uses Prettier today for `.js`, `.jsx`, `.ts`, `.tsx`, `.json`, `.css`, `.scss`, `.html`, `.yaml`, `.yml`, GitHub workflow files, and `.pug` through a plugin (see `_prettier_check`, `_prettier_write` and the Pug candidates in `taidy/cli.py`). Markdown moves to mdformat in its own ticket.

For each of those file types, find the best maintained replacement and recommend one. Start with Biome, dprint (with its plugins), oxfmt and yamlfmt, and include any other serious candidate. For each recommendation, record:

- maintenance (recent releases, maintainers);
- whether it only changes layout or can change meaning;
- install route, preferring a PyPI package so `uvx` can be the fallback (Taidy's existing transient pattern), then a single binary;
- how far its output differs from Prettier's on this repository and on one other real repository (count files changed on first run);
- speed on the same files.

Try each candidate with `uvx`, `npx` or a downloaded binary in a scratch directory; do not change Taidy's adapters.

Deliverable: the comparison and recommendation in this ticket's Summary, plus one `backlog` ticket per recommended switch, each naming the file types and tool. If Prettier stays best for a file type, say why.

Out of scope: changing any adapter; Markdown.

## History

- 2026-12-04T22:54:42Z jolly-zinc-zander → cold-read
- 2026-12-04T22:55:37Z jolly-zinc-zander cold-read → todo
- 2026-12-04T22:58:24Z jolly-zinc-zander: renumbered from TASK-D8H8ZA
