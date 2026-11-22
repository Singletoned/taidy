---
title: Do not run Prettier over Jinja templates saved as .html
status: backlog
created: 2026-11-22
---

## Description

In injustice-league, `taidy .` ran Prettier over Jinja templates with an .html extension. It joined `{% extends %}{% block %}` tags onto single lines and split `{% if %}` tags inside attributes across lines. It then failed outright on a `<tr>` whose cells came from a macro ("Unexpected closing tag tr"), leaving some files rewritten and others not. The workaround was renaming the templates to .jinja. Suggestion: skip .html files that contain `{%` or `{{`, or document that templates should use .jinja/.j2 extensions.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/injustice-league

## History

- 2026-11-22T11:05:04Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:04Z jolly-maroon-jay: changed notes
