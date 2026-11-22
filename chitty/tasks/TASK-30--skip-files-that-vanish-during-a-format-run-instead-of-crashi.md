---
title: Skip files that vanish during a format run instead of crashing
status: doing
labels:
  - reliability
depends_on:
  - TASK-21
created: 2026-11-22
---

## Description

When a file is deleted while taidy formats it, the run crashes. `_execute_format_phase` (`taidy/cli.py`) snapshots every formatter input with `Path(file).read_bytes()` (`_snapshot_file_contents`), runs the formatters, then reads each file again to find what changed (`_changed_format_batches`). A file that disappears in between raises `FileNotFoundError` and taidy exits with a traceback. Seen in practice (circuitry, 2026-10-31): `mate format` ran while `mate dev` regenerated a Git-ignored `output/` directory, and `_changed_format_batches` raised `FileNotFoundError: output/2026-11.html`. The lint phase would then also pass the vanished file to a linter.

### Design

- `_snapshot_file_contents` records `None` for a file that raises `FileNotFoundError`. Other `OSError`s still propagate.
- Add a pure function `compare_snapshots(before: dict[str, bytes | None], after: dict[str, bytes | None]) -> tuple[set[str], set[str]]` returning `(changed, vanished)` over the same keys: a file is vanished when `after` is `None`, changed when `after` is not `None` and differs from `before`, and in neither set otherwise. `_changed_format_batches` uses it; vanished files are dropped from later format passes.
- Before the lint phase in `process_files`, in every mode including `Mode.LINT`, drop from the lint batches every file that no longer exists, whether it vanished during formatting or before. `_execute_format_phase` may change its return type to also return the vanished files; accumulate them across format passes and the pre-lint filter in one set, so each file is warned about and recorded once.
- Each vanished file is logged once as a warning, `<file> disappeared during the run; it was not checked`, and added once to `not_checked` as `<file>: disappeared during the run`. It does not change the exit code.

Hypothesis is the property-testing tool; if it is not yet in `[dependency-groups] dev` in `pyproject.toml` (`TASK-10` adds it), add it and run `uv lock`. Create `compare_snapshots` raising `NotImplementedError` first, so the tests fail on behaviour rather than at import.

Out of scope: Git-ignored directories (`TASK-12`); locking files against concurrent writers; files that vanish before taidy reads them for other checks.

## Acceptance Criteria

- [ ] A Hypothesis property test in `tests/unit/test_vanishing_files.py` generates `before` and `after` snapshots over the same keys, each value `None` or bytes drawn so that equal and unequal pairs both occur. It asserts `compare_snapshots` returns `changed` and `vanished` that are disjoint subsets of the keys, `vanished` is exactly the keys whose `after` is `None`, and `changed` is exactly the keys whose `after` is not `None` and differs from `before`. It fails with the `NotImplementedError` stub.
- [ ] A Hypothesis property test calls `process_files` in `Mode.BOTH` on 1 to 5 real `.md` files in a temporary directory (created inside the test body), with `taidy.cli.is_command_available` patched to return true and `taidy.cli.execute_batched_command` patched (inside the test body) with a side effect that, on the first format call (a call whose signature args contain `--write`), rewrites a generated subset of the files and deletes another generated subset; the two subsets may overlap. It asserts no exception, `exit_code` 0, `not_checked` holding exactly one `<file>: disappeared during the run` per deleted file, no lint call receiving a deleted file, every non-deleted file passed to some lint call, and every rewritten non-deleted file passed to a second format call. It fails on today's code whenever a file is deleted.
- [ ] `make test`, `make typecheck` and `make check` pass.

## History

- 2026-11-22T13:30:37Z jolly-maroon-jay → backlog
- 2026-11-22T13:30:57Z jolly-maroon-jay: changed parent
- 2026-11-22T13:32:46Z jolly-maroon-jay: changed dependencies, description, acceptance criteria
- 2026-11-22T13:32:46Z jolly-maroon-jay backlog → planning
- 2026-11-22T13:33:00Z jolly-maroon-jay planning → cold-read
- 2026-11-22T13:33:44Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T13:33:44Z jolly-maroon-jay cold-read → planning
- 2026-11-22T13:33:44Z jolly-maroon-jay planning → todo
- 2026-11-22T16:58:31Z calm-coral-puffin todo → doing
