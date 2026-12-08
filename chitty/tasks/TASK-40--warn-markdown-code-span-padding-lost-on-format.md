---
title: "Warn: Markdown code-span padding lost on format"
status: planning
labels:
  - formatting
created: 2026-12-07
---

## Description

CommonMark renders a code span that starts and ends with one space without those spaces, so Prettier (today's `.md` formatter) and mdformat (`TASK-33`) both rewrite `` ` a@b.test ` `` to `` `a@b.test` ``. Warn once per file, before formatting.

Add a pure function `find_padded_code_spans(text: str) -> list[int]` in `taidy/cli.py`, next to `find_conflict_marker_lines`. It returns one 1-based line number per span that would lose its padding, in order. Find spans as CommonMark does (backtick runs, `\` escapes, fenced code blocks skipped), but only within one line: an approximation, as CommonMark spans can cross lines. "Space" means U+0020 only.

Flag a span whose content is one space, then text that neither starts nor ends with a space or backtick, then one space. Flagged: `` ` x ` ``, `` ` a b ` ``. Not flagged: `` `  x  ` ``, `` ` x` ``, `` `   ` ``, and ``` `` `x` `` ``` (an idiom both formatters keep).

In `process_files`, the preflight loop already reads each file's bytes for the conflict-marker check (skipped on `--dry-run`). For `.md` files, decode those bytes (UTF-8, `errors="replace"`); no second read. Only if there were no conflict markers, print one line per file with results to stderr, as conflict findings are printed (so `-q` does not hide it): `f"{file}:{first_line}: {count} code span(s) will lose padding when formatted (CommonMark trims one space from each end); double the spaces to keep it"`. Exit code, `errors` and JSON output are unchanged.

Keep it fast: skip files whose bytes contain neither ``b"` "`` nor ``b" `"``; compile regexes at module level; one pass per file.

Add `markdown-it-py` to the `dev` dependency group in `pyproject.toml` and update `uv.lock` (`uv lock`); runtime stays standard-library only. Add an `## [Unreleased]` section to `CHANGELOG.md` with the change.

Out of scope: other Markdown surprises, a `gotchas` command, other file types.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_matches_commonmark`. Generate documents of one-line paragraphs separated by blank lines, each line holding at most one span-like form (the forms above, escaped backticks, unclosed openers, runs of 1–3 backticks), with some lines inside unindented, closed fences of three backticks or tildes; no tabs, CR or leading indentation. The generator records which lines got a span padded with exactly one space. `find_padded_code_spans` returns exactly those recorded lines where `markdown-it-py` (`MarkdownIt("commonmark")`, paragraph `map[0]` gives the line) finds a `code_inline` whose `content` neither starts nor ends with a space or backtick. Stub the function first so the test fails, not the import.
- [ ] New test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_process_files_warns`, patching `is_command_available` and `execute_batched_command` as `test_preflight` in `tests/unit/test_conflict_markers.py` does: for `Mode.FORMAT`, a `.md` file with padded spans on lines 3 and 5 prints exactly one line, `<path>:3: 2 code span(s) will lose padding when formatted (CommonMark trims one space from each end); double the spaces to keep it`, to stderr, exit code is 0 and the formatter runs; the same text in a `.py` file, with `dry_run=True`, or in a `.md` file that also has a conflict marker prints no such line. Regression tests: `tests/unit/test_conflict_markers.py`.
- [ ] New Hypothesis property test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_doubling_clears`: for the same generated documents, doubling the single space at each end of every flagged span makes `find_padded_code_spans` return `[]`.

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
- 2026-12-07T23:27:48Z intrepid-jade-jay: changed description, acceptance criteria
- 2026-12-07T23:27:56Z intrepid-jade-jay: changed description, acceptance criteria
- 2026-12-07T23:28:00Z intrepid-jade-jay planning → cold-read
- 2026-12-07T23:29:22Z intrepid-jade-jay: changed description, acceptance criteria
- 2026-12-07T23:29:24Z intrepid-jade-jay cold-read → planning
- 2026-12-07T23:29:26Z intrepid-jade-jay planning → todo
- 2026-12-08T08:36:43Z intrepid-jade-jay todo → planning
