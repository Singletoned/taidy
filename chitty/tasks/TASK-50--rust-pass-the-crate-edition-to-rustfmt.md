---
title: "Rust: pass the crate edition to rustfmt"
status: todo
labels:
  - formatting
created: 2026-12-17
moved_from: TASK-PTNDSP
---

## Description

`taidy` runs `rustfmt` without `--edition` (the `.rs` entries in `taidy/cli.py`), so `rustfmt` parses files as Rust 2015 unless a `rustfmt.toml` sets an edition. So a Rust 2024 crate with no `rustfmt.toml` (found in make-mate) fails: `error: let chains are only allowed in Rust 2024 or later`.

Wanted: for a `.rs` file inside a Cargo package, `taidy` passes `--edition <E>` to `rustfmt` in format and lint modes, where `<E>` is the package's edition as Cargo resolves it.

How to find the edition:

- Walk up from the file to the nearest `Cargo.toml`. If there is none, run `rustfmt` without `--edition`, as today.
- Ask Cargo rather than parsing TOML: `cargo metadata --no-deps --offline --format-version 1 --manifest-path <that Cargo.toml>` lists packages with their resolved `edition` and `manifest_path`, including workspace inheritance. It works offline and writes no `Cargo.lock` (checked with Cargo 1.99.1).
- Use the edition of the package whose `manifest_path` is that `Cargo.toml`. If none matches (a virtual workspace root), run without `--edition`.
- If `cargo` is not on `PATH`, log a warning that Rust editions cannot be resolved and run without `--edition`. The published Docker image ships `rustfmt` but not `cargo` (`Dockerfile`), so failing here would break Rust there.
- If `cargo metadata` fails, `taidy` exits nonzero with an error naming the `Cargo.toml` and showing Cargo's error output, rather than guessing.

Files from packages with different editions in one run must each get their own edition.

Decision: the package edition overrides any `edition` in `rustfmt.toml`, because `rustfmt` lets `--edition` override its config and `cargo fmt` always passes it (checked with `rustfmt` 1.10 and `cargo fmt -v`), so `taidy` matches `cargo fmt`.

Out of scope: running `cargo fmt` (it formats whole crates); adding `cargo` to the Docker image.

No property test: the edition comes from an external process, and the behaviour is a small fixed set of cases, each tested below.

Regression tests: `tests/unit/test_adapter_inventory.py`.

## Acceptance Criteria

- [ ] New tests in `tests/integration/test_rust_edition.py` (class `RustEditionIntegrationTest`) run `taidy` with real `rustfmt` and `cargo` in one run over a 2024 crate with a let chain and a `rustfmt.toml` setting `edition = "2015"`, and a 2015 crate using `async` as an identifier. Format exits 0 and reformats both; lint then exits 0. Tests fail, not skip, when `rustfmt` or `cargo` is missing.
- [ ] A test in the same class shows that a workspace member with `edition.workspace = true` (workspace edition 2024) and a let chain formats and lints with exit 0.
- [ ] Regression test (passes today; must keep passing): a test in the same class shows that a let-chain `.rs` file beside a `rustfmt.toml` setting `edition = "2024"` formats and lints with exit 0, with no `--edition` in the `taidy --verbose` `Running: rustfmt` lines, when there is no `Cargo.toml` above it and when it sits beside a virtual workspace root `Cargo.toml`.
- [ ] A test in the same class shows that the same file inside a valid 2015 package, with `PATH` holding `rustfmt` but no `cargo`, formats and lints with exit 0, the warning, and no `--edition` in the `Running: rustfmt` lines.
- [ ] A test in the same class shows that a `.rs` file under a malformed `Cargo.toml` makes `taidy` exit nonzero with output naming that `Cargo.toml` and containing Cargo's parse error.

## History

- 2026-12-17T18:44:48Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:49Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:46:09Z intrepid-amber-dormouse: changed title, labels, description
- 2026-12-17T18:46:09Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-PTNDSP
- 2026-12-17T21:06:18Z plan-loop: changed owner
- 2026-12-17T21:06:18Z plan-loop to-plan → planning
- 2026-12-17T21:07:28Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T21:07:33Z plan-loop planning → cold-read
- 2026-12-17T21:08:08Z plan-loop: cold read
- 2026-12-17T21:08:10Z plan-loop cold-read → planning
- 2026-12-17T21:08:37Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:08:42Z plan-loop: changed description
- 2026-12-17T21:08:47Z plan-loop planning → cold-read
- 2026-12-17T21:09:18Z plan-loop: cold read
- 2026-12-17T21:09:19Z plan-loop cold-read → planning
- 2026-12-17T21:09:35Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:09:37Z plan-loop planning → cold-read
- 2026-12-17T21:10:09Z plan-loop: cold read
- 2026-12-17T21:10:09Z plan-loop cold-read → planning
- 2026-12-17T21:10:28Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:10:29Z plan-loop planning → cold-read
- 2026-12-17T21:10:47Z plan-loop: cold read
- 2026-12-17T21:10:47Z plan-loop cold-read → planning
- 2026-12-17T21:10:58Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:10:59Z plan-loop planning → cold-read
- 2026-12-17T21:11:29Z plan-loop: cold read
- 2026-12-17T21:11:30Z plan-loop cold-read → planning
- 2026-12-17T21:11:38Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:11:39Z plan-loop planning → cold-read
- 2026-12-17T21:12:04Z plan-loop: cold read
- 2026-12-17T21:12:05Z plan-loop cold-read → planning
- 2026-12-17T21:12:10Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:12:11Z plan-loop planning → cold-read
- 2026-12-17T21:12:53Z plan-loop: cold read
- 2026-12-17T21:12:53Z plan-loop cold-read → planning
- 2026-12-17T21:12:56Z plan-loop planning → to-approve
- 2026-12-17T21:13:23Z plan-loop: changed owner
- 2026-12-17T21:19:32Z human to-approve → todo
