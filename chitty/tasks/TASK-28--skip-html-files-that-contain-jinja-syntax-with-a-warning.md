---
title: Skip `.html` files that contain Jinja syntax, with a warning
status: doing
labels:
  - formatting
created: 2026-11-22
---

## Description

In injustice-league, `taidy .` ran Prettier over Jinja templates saved as `.html`. It joined `{% extends %}{% block %}` tags onto one line, split `{% if %}` tags inside attributes, and then failed on a `<tr>` whose cells came from a macro ("Unexpected closing tag tr"), leaving some files rewritten and others not.

Decision (2026-11-22): do not format or lint a plain `.html` file whose bytes contain `{%` or `{{`. This also catches Angular and Handlebars interpolation, which is intended. A file with only `{# ... #}` comments is not skipped.

### What to build

- A pure helper `has_template_syntax(content: bytes) -> bool` in `taidy/cli.py`. It works on bytes, so non-UTF-8 files never raise.
- In `process_files`, in the grouping loop near line 1436, after the `JINJA_HTML_SUFFIX` mapping, when `mapped_ext == ".html"` (so `*.jinja.html` still maps to djlint, and `.HTML` counts), read the file with `Path(file).read_bytes()`. If `has_template_syntax` is true:
  - append exactly `f"{file}: template syntax in .html; rename to .jinja.html or .j2"` to `not_checked`;
  - log one `logger.warning` naming the file, per file (do not use `warned_extensions`);
  - `continue`, so the file is never grouped and does not also get a "no adapter" entry.
- In the unit test, scope call assertions to the Prettier and djlint command signatures, because other selectors (such as the TruffleHog `.security` selector, until `TASK-24` lands) may also receive files. This covers explicit files and directory discovery, in every mode, because both reach the same loop. A skipped file does not change the exit code.
- Read errors such as a missing file propagate; do not catch them. `test_every_non_security_selector_dispatches_to_its_first_candidate` in `tests/unit/test_adapter_inventory.py` passes a `fixture.html` that does not exist, and it already patches `taidy.cli.Path.read_bytes` to return `b""` (line 136); keep that patch and do not add a second one.

### Property testing

Use Hypothesis, with `@given` inside `unittest.TestCase`. `TASK-15` adds it; if this lands first, add `hypothesis` to `[dependency-groups] dev` and update `uv.lock` (the runtime stays standard-library only).

Properties of `has_template_syntax`:

- For any `base` from `st.binary()`, any position `pos` in `range(len(base) + 1)` and any marker from `st.sampled_from([b"{%", b"{{"])`, `base[:pos] + marker + base[pos:]` gives `True`.
- For any bytes with no `{` (`st.binary()` with byte `0x7b` removed), the result is `False`.
- Fixed examples: `b"{}"`, `b"{ %"`, `b"{"` and `b"%}"` give `False`. These reject an implementation that matches a lone `{`.

### Out of scope

Formatting templates (djlint stays `unavailable` in the manifest); `.htm`, `.vue`, `.svelte` and other extensions; configuration to turn the check off.

## Acceptance Criteria

- [ ] `tests/unit` has the two Hypothesis properties and the fixed `False` examples for `has_template_syntax`.
- [ ] A unit test builds a real temporary directory holding `page.html` (plain HTML), `base.html` (`{% extends "x.html" %}{% block a %}{% endblock %}`) and `t.jinja.html` (containing `{%`). It patches `taidy.cli.is_command_available` to `True` and `taidy.cli.execute_batched_command`. For each of `Mode.FORMAT`, `Mode.LINT` and `Mode.BOTH` (`subTest`), and for both the directory and `base.html` passed explicitly: no Prettier call receives `base.html`, a Prettier call receives `page.html` (directory case), `t.jinja.html` is grouped for djlint, `not_checked` has exactly the `base.html` entry and nothing for `page.html`, `logger.warning` is called once naming `base.html`, and the exit code is 0. It fails today.
- [ ] A Docker test in `tests/docker_tests/test_html.py`, in the `node18` environment (which has Prettier), runs `taidy format` on a Jinja `.html` file that Prettier would rewrite (`{% extends %}`, `{% block %}` and `{% endblock %}` on separate lines). It asserts the file is byte-for-byte unchanged, exit 0, and `template syntax in .html` in stdout or stderr. It fails today, and the review note quotes `make test-docker` showing it passing.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/injustice-league

Taidy already routes `*.jinja.html` to `djlint` (`JINJA_HTML_SUFFIX`, `taidy/cli.py:91`, adapter manifest status `unavailable`). Plain `.html` goes to Prettier regardless of content.

## History

- 2026-11-22T11:05:04Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:04Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:42Z jolly-maroon-jay: changed labels, notes
- 2026-11-22T11:15:15Z jolly-maroon-jay: changed title, description, acceptance criteria
- 2026-11-22T11:22:21Z jolly-maroon-jay backlog → cold-read
- 2026-11-22T11:23:55Z jolly-maroon-jay: changed description, acceptance criteria
- 2026-11-22T11:23:55Z jolly-maroon-jay cold-read → planning
- 2026-11-22T11:24:32Z jolly-maroon-jay planning → cold-read
- 2026-11-22T11:25:02Z jolly-maroon-jay: changed description
- 2026-11-22T11:25:02Z jolly-maroon-jay cold-read → todo
- 2026-11-22T13:14:02Z lively-ginger-raven todo → doing
