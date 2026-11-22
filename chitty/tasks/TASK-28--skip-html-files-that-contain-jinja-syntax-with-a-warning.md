---
title: Skip `.html` files that contain Jinja syntax, with a warning
status: cold-read
labels:
  - formatting
created: 2026-11-22
---

## Description

In injustice-league, `taidy .` ran Prettier over Jinja templates saved as `.html`. It joined `{% extends %}{% block %}` tags onto one line, split `{% if %}` tags inside attributes, and then failed on a `<tr>` whose cells came from a macro ("Unexpected closing tag tr"), leaving some files rewritten and others not.

Decision (2026-11-22): do not format or lint a plain `.html` file (not `*.jinja.html`, which already maps to djlint) whose bytes contain `{%` or `{{`. Add a pure helper `has_template_syntax(content: bytes) -> bool`, so non-UTF-8 files never raise. Use it in `process_files` (`taidy/cli.py`, the extension grouping loop near line 1436) for both explicit files and directory discovery. Instead of grouping such a file, add `<file>: template syntax in .html; rename to .jinja.html or .j2` to `not_checked` and log one warning naming the file. A skipped file does not change the exit code. `{{` also matches Angular and Handlebars interpolation; those files are skipped too, which is accepted.

Property testing: use Hypothesis (`TASK-15` adds it; add it to `[dependency-groups] dev` if this lands first). Properties of `has_template_syntax`: for any bytes, inserting `{%` or `{{` at any position gives `True`; any bytes without `{` give `False`.

Out of scope: formatting templates (djlint stays `unavailable` in the manifest); other extensions; configuration to turn the check off.

## Acceptance Criteria

- [ ] `tests/unit` has the two Hypothesis properties of `has_template_syntax`.
- [ ] A unit test runs `process_files` on a directory holding `page.html` (plain HTML) and `base.html` (`{% extends "x.html" %}{% block a %}{% endblock %}`), with Prettier reported available and `subprocess.run` patched. No Prettier call receives `base.html`, a Prettier call receives `page.html`, `not_checked` has the `base.html` entry, and the exit code is 0. The same holds when `base.html` is passed as an explicit file. Both fail today.
- [ ] A Docker test in `tests/docker_tests/test_html.py` shows a Jinja `.html` file left byte-for-byte unchanged by `taidy format`, with the warning in the output.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/injustice-league

Taidy already routes `*.jinja.html` to `djlint` (`JINJA_HTML_SUFFIX`, `taidy/cli.py:91`, adapter manifest status `unavailable`). Plain `.html` goes to Prettier regardless of content.

## History

- 2026-11-22T11:05:04Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:04Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:42Z jolly-maroon-jay: changed labels, notes
- 2026-11-22T11:15:15Z jolly-maroon-jay: changed title, description, acceptance criteria
- 2026-11-22T11:22:21Z jolly-maroon-jay backlog → cold-read
