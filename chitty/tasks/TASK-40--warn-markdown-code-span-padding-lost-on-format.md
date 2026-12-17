---
title: "Warn: Markdown code-span padding lost on format"
status: done
labels:
  - formatting
created: 2026-12-07
---

## Description

CommonMark renders a code span that starts and ends with one space without those spaces, so Prettier (today's `.md` formatter) and mdformat (`TASK-33`) both rewrite `` ` a@b.test ` `` to `` `a@b.test` ``. Warn once per file, before formatting.

Add a pure function `find_padded_code_spans(text: str) -> list[int]` in `taidy/cli.py`, next to `find_conflict_marker_lines`. It returns one 1-based line number per span that would lose its padding, in order. Find spans as CommonMark does (backtick runs, `\` escapes, fenced code blocks skipped), but only within one line: an approximation, as CommonMark spans can cross lines. "Space" means U+0020 only.

Flag a span whose content is one space, then text that neither starts nor ends with a space or backtick, then one space. Flagged: `` ` x ` ``, `` ` a b ` ``. Not flagged: `` `  x  ` ``, `` ` x` ``, `` `   ` ``, and ``` `` `x` `` ``` (an idiom both formatters keep).

In `process_files`, the preflight loop already reads each file's bytes for the conflict-marker check (skipped on `--dry-run`). For `.md` files, decode those bytes (UTF-8, `errors="replace"`); no second read. Only if there were no conflict markers, print one line per file with results to stderr, as conflict findings are printed (so `-q` does not hide it): `f"{file}:{first_line}: {count} code span(s) will lose padding when formatted (CommonMark trims one space from each end); double the spaces to keep it"`. Exit code, `errors` and JSON output are unchanged.

Keep it fast: skip files whose bytes contain neither `` b"` " `` nor `` b" `" ``; compile regexes at module level; one pass per file.

Add `markdown-it-py` to the `dev` dependency group in `pyproject.toml` and update `uv.lock` (`uv lock`); runtime stays standard-library only. Add an `## [Unreleased]` section to `CHANGELOG.md` with the change.

Out of scope: other Markdown surprises, a `gotchas` command, other file types.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_matches_commonmark`. Generate documents of one-line paragraphs separated by blank lines; no tabs, CR or indentation. Each line is either one escaped backtick or unclosed opener, or one or more well-formed spans (the forms above, runs of 1–3 backticks) joined by non-empty text of letters, digits and spaces, as in `` `5` x `2` ``. Some groups of plain-text lines (letters, digits, spaces and padded-span-like text without three backticks in a row) sit inside closed, unindented fences of three backticks or tildes; nothing inside may close the fence. The generator records each span's line and whether it padded it with exactly one space. Expected result: the line (1-based) of each span recorded as padded outside fences, in order. Also check `markdown-it-py` (`MarkdownIt("commonmark")`) agrees: each paragraph (line `map[0] + 1`) has one `code_inline` per generated span, in order. Stub the function first so the test fails, not the import.
- [x] New test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_process_files_warns`, patching `is_command_available` and `execute_batched_command` as `test_preflight` in `tests/unit/test_conflict_markers.py` does: for `Mode.FORMAT`, a `.md` file with padded spans on lines 3 and 5 prints exactly one line, `<path>:3: 2 code span(s) will lose padding when formatted (CommonMark trims one space from each end); double the spaces to keep it`, to stderr, exit code is 0 and the formatter runs; the same text in a `.py` file, with `dry_run=True`, or in a `.md` file that also has a conflict marker prints no such line. Regression tests: `tests/unit/test_conflict_markers.py`.
- [x] New Hypothesis property test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_doubling_clears`: for the same generated documents, doubling the spaces at the positions the generator recorded for padded spans makes `find_padded_code_spans` return `[]`.
- [x] New test `tests/unit/test_code_span_padding.py::CodeSpanPaddingTests::test_adjacent_spans`: `find_padded_code_spans` returns `[]` for `` How about `5` x `2`? ``.

## Plan

Expand the shared document generator to cover varied span contents, padding, separators and fenced groups; verify both properties and existing checks, then hand off for review.

## Notes

### 2026-12-07T22:20:22Z intrepid-jade-jay

Suggestion origin: shelfpath

### 2026-12-17T21:11:46Z brisk-umber-dormouse

The new CommonMark property failed against the stub on `\u0060 1 \u0060`: expected line 1, got no lines.

### 2026-12-17T21:15:04Z vivid-khaki-gannet

Review failed (tests): The document generator omits required input classes, weakening both properties.
1: fail - `documents()` generates only single alphanumeric words for span contents, always joins spans with `x`, and uses a fixed one-line fence body. Generate the specified forms including multiword and already-double-padded spans, variable nonempty alphanumeric/space separators, and varied groups of plain and span-like lines inside both fence types. `make test` passes; replacing the scanner with an empty stub made `test_matches_commonmark` fail on `\u0060 1 \u0060` with `[] != [1]`.
2: pass - `make test` passes including the conflict-marker regression tests; patching `taidy.cli.find_padded_code_spans` to return `[]` makes `test_process_files_warns` fail because stderr is empty instead of the warning.
3: fail - `test_doubling_clears` uses the same incomplete generator as criterion 1; extend it as above and ensure doubling is applied only at recorded padded spans. `make test` passes; fault injection returning `[1]` makes this test fail with `[1] != []`.
4: pass - `make test` passes; fault injection returning `[1]` makes `test_adjacent_spans` fail with `[1] != []`.

### 2026-12-17T21:18:56Z sunny-dusky-gannet

Reviewed: The expanded generator resolves the earlier review findings; make test and make typecheck pass.
1: pass - make test passes; in-memory patch of test_code_span_padding.find_padded_code_spans to return [] makes test_matches_commonmark fail on `1` with [] != [1], using .venv/bin/python and unittest.
2: pass - make test includes conflict-marker regressions; patching taidy.cli.find_padded_code_spans to return [] makes test_process_files_warns fail because stderr is empty rather than the warning.
3: pass - make test passes; patching test_code_span_padding.find_padded_code_spans to return [1] makes test_doubling_clears fail with [1] != [].
4: pass - make test passes; patching test_code_span_padding.find_padded_code_spans to return [1] makes test_adjacent_spans fail with [1] != [].

## Summary

Expanded generated documents with multiword and double-padded spans, varied separators and fenced groups. Both properties, make test, make typecheck and make format pass; earlier stub-failure evidence is recorded in the notes.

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
- 2026-12-08T08:36:49Z intrepid-jade-jay: changed acceptance criteria
- 2026-12-08T08:36:51Z intrepid-jade-jay planning → cold-read
- 2026-12-08T08:37:39Z intrepid-jade-jay: changed acceptance criteria
- 2026-12-08T08:37:40Z intrepid-jade-jay cold-read → planning
- 2026-12-08T08:37:41Z intrepid-jade-jay planning → cold-read
- 2026-12-08T08:38:27Z intrepid-jade-jay: changed acceptance criteria
- 2026-12-08T08:38:28Z intrepid-jade-jay cold-read → planning
- 2026-12-08T08:38:29Z intrepid-jade-jay planning → todo
- 2026-12-17T21:10:54Z brisk-umber-dormouse todo → doing
- 2026-12-17T21:11:02Z brisk-umber-dormouse: ran work with agent_command
- 2026-12-17T21:11:09Z brisk-umber-dormouse: wrote the plan
- 2026-12-17T21:11:46Z brisk-umber-dormouse: changed notes
- 2026-12-17T21:12:56Z brisk-umber-dormouse: changed summary
- 2026-12-17T21:13:15Z brisk-umber-dormouse: changed owner
- 2026-12-17T21:13:15Z brisk-umber-dormouse doing → review
- 2026-12-17T21:14:26Z vivid-khaki-gannet: ran review with agent_command
- 2026-12-17T21:15:04Z vivid-khaki-gannet: changed acceptance criteria, notes
- 2026-12-17T21:15:04Z vivid-khaki-gannet review → doing
- 2026-12-17T21:16:15Z eager-fawn-quail: ran work with agent_command
- 2026-12-17T21:16:26Z eager-fawn-quail: wrote the plan
- 2026-12-17T21:16:56Z eager-fawn-quail: changed summary
- 2026-12-17T21:17:06Z eager-fawn-quail: changed owner
- 2026-12-17T21:17:06Z eager-fawn-quail doing → review
- 2026-12-17T21:18:22Z sunny-dusky-gannet: ran review with agent_command
- 2026-12-17T21:18:56Z sunny-dusky-gannet: changed notes; ticked acceptance criteria
- 2026-12-17T21:18:56Z sunny-dusky-gannet review → done
