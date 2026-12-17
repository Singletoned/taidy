---
title: "Rust: pass the crate edition to rustfmt"
status: planning
labels:
  - formatting
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-PTNDSP
---

## Description

Found in make-mate (a Rust 2024 crate with no `rustfmt.toml`) on 2026-12-15. `taidy` runs `rustfmt` without `--edition` (see the `rustfmt` adapters in `taidy/cli.py`), so `rustfmt` assumes 2015 and fails on 2024 syntax: `error: let chains are only allowed in Rust 2024 or later` at `src/lib.rs:119`. `cargo fmt` works because it passes the edition from `Cargo.toml`.

Wanted: `taidy` formats and checks Rust files with the edition from the nearest `Cargo.toml` (`package.edition`), or delegates to `cargo fmt`, so a 2024 crate formats without a `rustfmt.toml` workaround. A `rustfmt.toml` that sets an edition must still win.

The other two issues from the same report are split out: partial writes when one file fails, and Makefile final newlines.

## Notes

### 2026-12-17T18:44:49Z intrepid-amber-dormouse

Suggestion origin: make-mate

## History

- 2026-12-17T18:44:48Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:49Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:46:09Z intrepid-amber-dormouse: changed title, labels, description
- 2026-12-17T18:46:09Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-PTNDSP
- 2026-12-17T21:06:18Z plan-loop: changed owner
- 2026-12-17T21:06:18Z plan-loop to-plan → planning
