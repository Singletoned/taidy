---
title: "Warn: Markdown code-span padding lost on format"
status: planning
labels:
  - formatting
created: 2026-12-07
---

## Description

CommonMark renders a code span that starts and ends with one space without those spaces, so Prettier (today's `.md` formatter) and mdformat (`TASK-33`) both rewrite `` ` a@b.test ` `` to `` `a@b.test` ``. This silently changed a shelfpath ticket.

Add a pure function `find_padded_code_spans(text: str) -> list[int]` in `taidy/cli.py`, next to `find_conflict_marker_lines`. It returns one 1-based line number per span that would lose its padding, in order. "Space" means U+0020 only.

- A span opens with a run of N backticks not preceded by `\` and closes at the next run of exactly N backticks on the same line. With no closer, scanning resumes after the opening run. Spans across lines are ignored.
- Flag a span whose content starts and ends with exactly one space around non-space characters, unless the inner content starts or ends with a backtick (the ``` `` `x` `` ``` idiom, which both formatters keep). Flagged: `` ` x ` ``, `` ` a b ` ``. Not flagged: `` `  x  ` ``, `` ` x` ``, `` `   ` ``, ``` `` `x` `` ```.
- Skip fenced code blocks: a fence is a line of up to 3 spaces then 3+ of one character, backtick or tilde; the block ends at a line of the same character, at least as long, followed only by spaces, or at end of file.

In `process_files`, the preflight loop already reads each file's bytes for the conflict-marker check (skipped on `--dry-run`). For `.md` files, decode those bytes (UTF-8, `errors="replace"`); no second read. Collect the results and, only if there were no conflict markers, print each as `print(f"{file}:{line}: code span padding will be removed by formatting; double the spaces to keep it", file=sys.stderr)`, as conflict findings are printed (so `-q` does not hide it). Exit code, `errors` and JSON output are unchanged.

Keep it fast: skip files whose bytes contain neither ``b"` "`` nor ``b" `"``; compile regexes at module level; one pass per file.

Add an `## [Unreleased]` section to `CHANGELOG.md` with the change.

Out of scope: other Markdown surprises, a `gotchas` command, other file types.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_flagged_lines`: for documents of backtick-free lines, each holding at most one span drawn from the flagged and unflagged forms above (plus an escaped `` \` x ` ``), with some lines inside backtick or tilde fences, `find_padded_code_spans` returns exactly the line numbers of the flagged spans outside fences, in order. Stub the function first so the test fails, not the import.
- [ ] New test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_process_files_warns`, patching `is_command_available` and `execute_batched_command` as `test_preflight` in `tests/unit/test_conflict_markers.py` does: for `Mode.FORMAT`, a `.md` file whose line 3 holds `` ` a@b.test ` `` prints `<path>:3: code span padding will be removed by formatting; double the spaces to keep it` to stderr, exit code is 0 and the formatter runs; the same text in a `.py` file, in a `.md` file with `dry_run=True`, or in a `.md` file that also has a conflict marker prints no such warning. Regression tests: `tests/unit/test_conflict_markers.py`.

## Notes

### 2026-12-07T22:20:22Z intrepid-jade-jay

Suggestion origin: shelfpath

## History

- 2026-12-07T22:20:21Z intrepid-jade-jay → backlog
- 2026-12-07T22:20:22Z intrepid-jade-jay: changed notes
- 2026-12-07T22:55:52Z intrepid-jade-jay backlog → planning
- 2026-12-07T22:56:18Z intrepid-jade-jay: changed title, labels, description, acceptance criteria
- 2026-12-07T22:56:18Z intrepid-jade-jay planning → cold-read
- 2026-12-07T22:56:34Z intrepid-jade-jay: changed description, acceptance criteria
- 2026-12-07T22:56:51Z intrepid-jade-jay: changed acceptance criteria
- 2026-12-07T22:58:33Z intrepid-jade-jay: changed description, acceptance criteria
- 2026-12-07T22:58:44Z intrepid-jade-jay: changed description
- 2026-12-07T22:58:55Z intrepid-jade-jay: changed description
- 2026-12-07T22:58:57Z intrepid-jade-jay cold-read → planning
- 2026-12-07T22:58:59Z intrepid-jade-jay planning → todo
- 2026-12-07T23:27:23Z intrepid-jade-jay todo → planning
