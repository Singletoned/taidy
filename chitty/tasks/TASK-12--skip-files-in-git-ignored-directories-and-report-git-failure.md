---
title: Skip files in Git-ignored directories and report Git failures
status: doing
labels:
  - reliability
priority: high
depends_on:
  - TASK-21
created: 2026-11-13
---

## Description

`get_git_ignored_files` (`taidy/cli.py`) parses `git status --ignored --porcelain=v1`. Git reports a wholly ignored directory as a single `!! output/` line, so `discover_files_in_directory` still returns `output/a.py` and every file below it. Without `-z`, Git also quotes paths with spaces or special characters (`"dir with space/"`), which then never match. And when `git` is missing it catches `OSError` and logs at debug level, so ignore rules silently stop applying; a non-zero exit (for example 128, `dubious ownership`, when the Docker image runs over a host mount) is treated as "nothing ignored" in the same silent way. Checked 2026-11-22 with a scratch repository. `TASK-15` depends on this. Seen in practice: `mate format` ran while `mate dev` regenerated a Git-ignored `output/` directory, and taidy collected files in it (the crash itself is `TASK-30`).

### Design

- Run `git status --ignored --porcelain=v1 -z` in the Git root and parse the NUL-separated entries. Keep only `!!` entries, as paths relative to the Git root; an entry ending in `/` is an ignored directory.
- Add a pure function `is_git_ignored(relative_path: str, ignored_entries: frozenset[str]) -> bool`: true when the path is an entry, or when any entry ending in `/` is a prefix of it at a path-component boundary (`out/` covers `out/a.py`, not `output/a.py`). `discover_files_in_directory` uses it on each file's path relative to the Git root, in place of today's set lookup.
- When `git` cannot run (`OSError`), times out (`subprocess.TimeoutExpired`) or exits non-zero, raise `RuntimeError` naming the command, its exit code if any and its stderr; do not fall back to "nothing ignored". `main` does not catch it, so taidy exits non-zero with a traceback ending in that message. `analyze_project_files` (used by `taidy suggest`) also calls `discover_files_in_directory` and will raise the same way; that is intended.
- In the `Dockerfile` runtime stage, run `git config --system --add safe.directory '*'`, so Git works on a host-mounted workspace owned by another user and the new error does not break `taidy docker`.
- Non-Git directories keep today's behaviour (no Git call). Files named explicitly on the command line are not filtered, as today.

Hypothesis is the property-testing tool; if it is not yet in `[dependency-groups] dev` in `pyproject.toml` (`TASK-10` adds it), add it and run `uv lock`.

Out of scope: files that vanish during a run (`TASK-30`); filtering explicitly named files; changing `default_ignore_directories`.

## Acceptance Criteria

- [ ] A Hypothesis property test in `tests/unit/test_git_ignored.py` generates relative paths of one to three components drawn from `a`, `b`, `out`, `output` and `x y` (the last component ending in `.py`) and a set of ignored entries, each either one of those file paths or a directory prefix of one ending in `/`. It asserts `is_git_ignored` is true exactly when the path is an entry or an entry ending in `/` equals the path cut at a `/` boundary, so `out/` never covers `output/a.py`. It fails with a `NotImplementedError` stub created first.
- [ ] A Hypothesis property test with `@settings(max_examples=25, deadline=None)` (each example creates a real repository) builds a temporary Git repository with generated `.py` files from the criterion 1 alphabet, commits a generated subset of them (with `-c user.name=t -c user.email=t@t` and `--allow-empty`), and writes a `.gitignore` from a generated subset of `out/`, `a/b/`, `x y/`, `a.py` and `b/*.py`. It asserts `discover_files_in_directory(<root>)` returns exactly the `.py` files that `git status --ignored --porcelain=v1 -z --untracked-files=all` does not list as `!!`, built as `str(Path(root) / relative_path)` from the unresolved root and sorted as strings. It fails on today's code whenever a whole directory is ignored or a path contains a space.
- [ ] Unit tests call `discover_files_in_directory` on a temporary directory containing a `.git` directory with `taidy.cli.subprocess.run` patched: returning exit 128 with stderr `fatal: detected dubious ownership`; raising `FileNotFoundError`; and raising `subprocess.TimeoutExpired`. Each asserts a `RuntimeError` naming `git status`, and the first also its exit code and stderr. These fail on today's code. A guard (passes today) asserts a directory with `taidy.cli.find_git_root` patched to return `None` makes no `subprocess.run` call.
- [ ] A Docker test in `TestDockerBuild` asserts `git config --system --get-all safe.directory` in the image prints `*` (this pins the `Dockerfile` change; host-mount ownership is often not dubious on macOS, so the next part does not), then mounts a temporary Git repository with tracked `src/c.py` and Git-ignored `output/a.py` (via `.gitignore` `output/`) and runs `--dry-run lint .` in it: exit 0, stdout contains `src/c.py`, and `output/a.py` appears nowhere in stdout. The review note quotes `make test-docker` passing.
- [ ] `make test`, `make typecheck` and `make check` pass.

## Notes

The suggested implementation must first run the new regression tests against the current implementation and record that they fail.

Found while planning `TASK-15`: `get_git_ignored_files` (`taidy/cli.py:590`) parses `git status --ignored --porcelain=v1`, which reports a wholly ignored directory as one `!! ignored/` line, so `discover_files_in_directory` still returns `ignored/x.py`. It also swallows `OSError` (for example no `git` on `PATH`) at debug level, so ignore rules silently stop applying. `TASK-15` depends on this.

Merged from `TASK-26` (circuitry suggestion, 2026-10-31): `mate format` ran while `mate dev` regenerated gitignored `output/`; `_changed_format_batches` raised `FileNotFoundError: output/2026-11.html` from `Path(file).read_bytes()` (then `cli.py:1358`). Respecting `.gitignore` for whole directories would have avoided it.

Split 2026-11-22: the files-vanishing-mid-run half (the `TASK-26` crash in `_changed_format_batches`) moved to `TASK-30`; this ticket keeps Git-ignored directories and Git failures.

## History

- 2026-11-13T17:50:39Z tidy-navy-dormouse → backlog
- 2026-11-22T10:01:28Z jolly-maroon-jay: changed notes
- 2026-11-22T10:03:38Z jolly-maroon-jay: changed acceptance criteria
- 2026-11-22T11:05:54Z jolly-maroon-jay: changed notes
- 2026-11-22T13:31:09Z jolly-maroon-jay: changed title, dependencies, description, acceptance criteria
- 2026-11-22T13:31:09Z jolly-maroon-jay backlog → planning
- 2026-11-22T13:31:26Z jolly-maroon-jay: changed notes
- 2026-11-22T13:31:26Z jolly-maroon-jay planning → cold-read
- 2026-11-22T13:32:35Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T13:32:35Z jolly-maroon-jay cold-read → planning
- 2026-11-22T13:32:36Z jolly-maroon-jay planning → todo
- 2026-11-22T16:37:47Z kind-pearl-stoat todo → doing
