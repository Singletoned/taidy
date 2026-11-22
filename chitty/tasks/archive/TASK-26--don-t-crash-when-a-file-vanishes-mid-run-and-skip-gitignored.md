---
title: Don't crash when a file vanishes mid-run (and skip gitignored files)
status: backlog
created: 2026-11-22
---

## Description

`taidy .` crashed with `FileNotFoundError` when a file it had collected was deleted before it re-read it after formatting. Two possible fixes, both worth considering:

1. Tolerate files that disappear mid-run: skip a vanished file (perhaps with a one-line notice) instead of crashing the whole run in `_changed_format_batches`.
2. Don't touch the file at all: the file was in `output/`, which is gitignored in that repo (`.gitignore:` `output/`). It looks like `taidy .` collected and formatted ignored, generated files. Respecting `.gitignore` would avoid both the race and pointless work on build output.

What happened (circuitry, 2026-10-31): `mate format` (which runs `uv run taidy .`) ran while the user's `mate dev` server was running. `mate dev` regenerates `output/` whenever a source file changes, and it had just seen edits, so it replaced the month pages while taidy was mid-run. A rerun a minute later passed with no changes. Traceback:

    File "/Users/singletoned/src/singletoned/taidy/taidy/cli.py", line 2147, in main
      result = process_files(files, mode, dry_run=dry_run)
    File "/Users/singletoned/src/singletoned/taidy/taidy/cli.py", line 1577, in process_files
      exit_code, format_errors = _execute_format_phase(format_batches)
    File "/Users/singletoned/src/singletoned/taidy/taidy/cli.py", line 1378, in _execute_format_phase
      current_batches = _changed_format_batches(current_batches, before_contents)
    File "/Users/singletoned/src/singletoned/taidy/taidy/cli.py", line 1358, in _changed_format_batches
      file for file, contents in before_contents.items() if Path(file).read_bytes() != contents
    FileNotFoundError: [Errno 2] No such file or directory: 'output/2026-11.html'

## Notes

Suggestion origin: circuitry

## Summary

Duplicate of `TASK-12`; details merged into its notes.

## History

- 2026-11-22T11:05:03Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:04Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:16Z jolly-maroon-jay: changed summary
- 2026-11-22T11:06:17Z jolly-maroon-jay backlog → archived
