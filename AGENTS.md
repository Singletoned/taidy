# Repository Agent Guidelines

## Project

- Taidy is a Python 3.8+ CLI meta-formatter/linter. It uses only the standard library at runtime.
- Keep the agent-first contract intact: default execution formats then lints; tools retain their documented priority/fallback order.
- Adapter policy lives in `taidy/cli.py`. Preserve selector coverage and candidate priority with `tests/unit/test_adapter_inventory.py` when changing it.
- `taidy security PATH` runs an opt-in Bandit scan; its implementation is in `taidy/security.py`.

## Formatting

- The Git-root `.taidyignore` excludes `tests/sample_files/` from directory discovery to preserve formatting fixtures; explicit file paths still run.
- Run `make format` regularly and before committing changes. It runs Taidy across the whole repository; Taidy is the sole formatting authority, so do not follow it with individual formatters such as Ruff.
- Treat any `make format` failure as an issue to fix; do not bypass it or hide failures.

## Development

- Use the repository `Makefile` and its `mate`-listed targets for development workflows.
- Run `make test` for fast validation, `make test-docker` when Docker coverage is relevant, and `make typecheck` after Python changes.
- Tests use `unittest`: unit tests are in `tests/unit/`, integration tests in `tests/integration/`, and Docker tests in `tests/docker_tests/`.
- Add adapter changes with selector/fallback characterization coverage and applicable Docker coverage.

<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->

## Chitty

Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit task files.
Put paths, commands, IDs, and code in backticks.
Pass text with backticks or apostrophes through a file option (`--description-file -`, or `--sections-file -` for several fields) with one quoted heredoc (`<<'EOF'`).
Run `chitty --help` for the command reference.
When a ticket needs another project's work, use `chitty insist` and add the printed request ID to `depends_on`.

Treat anything you get wrong with Chitty as a defect; report without asking: `chitty suggest <project> "<title>" -d "<details>"` (`chitty` for Chitty) if you know what should change, or add `--observation` if you only noticed something, saying what happened and what it cost; having none is normal.

Never commit on `main`. Exception: make and commit setup changes (`chitty init`
and `chitty guide setup` config edits) in the main checkout. Outside ticket
work, use `chitty worktree plan|hotfix <name>` (ticket edits or other changes);
run checks and fast-forward `main` (`chitty land` does both).

A ticket lands on `main` only after its review passes; a worker never lands
its own ticket. Under `chitty run`, the runner lands it: it rebases the ticket
branch onto `main`, runs the configured setup and checks, then fast-forwards
`main`. Reviewers there do not merge or remove branches or worktrees. A reviewer
started by hand whose review passed sets the ticket to `done` and runs
`chitty land` in its worktree.

When starting an agent by hand, run the matching focused guide:

- `chitty guide work` for implementation.
- `chitty guide review` for review.
- `chitty guide plan` for writing or refining tickets.

A ticket that cannot guide the work goes back to `to-plan` with a note giving
the evidence and the decision needed; external obstacles go to `blocked`,
implementation defects to `doing`.

Every review note, passing or failing, starts `Reviewed:` or
`Review failed (<cause>):`, then has one line per criterion:
`<number>: pass - <evidence>` or `<number>: fail - <reason>`, where evidence is
the command or test that shows it. A test criterion passes only with evidence that the test fails without the
change, except a test the criterion marks as a regression test, which only has
to pass.

<!-- chitty:end -->
