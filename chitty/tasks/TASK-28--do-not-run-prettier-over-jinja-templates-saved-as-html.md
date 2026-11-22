---
title: Do not run Prettier over Jinja templates saved as .html
status: backlog
labels:
  - formatting
created: 2026-11-22
---

## Description

In injustice-league, `taidy .` ran Prettier over Jinja templates with an .html extension. It joined `{% extends %}{% block %}` tags onto single lines and split `{% if %}` tags inside attributes across lines. It then failed outright on a `<tr>` whose cells came from a macro ("Unexpected closing tag tr"), leaving some files rewritten and others not. The workaround was renaming the templates to .jinja. Suggestion: skip .html files that contain `{%` or `{{`, or document that templates should use .jinja/.j2 extensions.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/injustice-league

Taidy already routes `*.jinja.html` to `djlint` (`JINJA_HTML_SUFFIX`, `taidy/cli.py:91`, adapter manifest status `unavailable`). Plain `.html` goes to Prettier regardless of content.

## History

- 2026-11-22T11:05:04Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:04Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:42Z jolly-maroon-jay: changed labels, notes
