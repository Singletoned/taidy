---
title: 'Makefile: keep the final newline on format'
status: to-plan
labels:
  - formatting
created: 2026-12-17
moved_from: TASK-VQ8MZ8
---

## Description

Found in make-mate on 2026-12-15: after `taidy` formatted `Makefile` and `tests/fixtures/*/Makefile`, Git showed `\ No newline at end of file`. Makefiles are formatted by `mbake format` (the `makefile` entry in `taidy/cli.py`), so `mbake` probably strips the final newline. POSIX text files, and some `make` versions, need one.

Wanted: formatting a Makefile that ends with a newline leaves it ending with exactly one newline. Planning should first reproduce with the `mbake` version taidy installs, then decide between an `mbake` option, a post-format fix in taidy, or an upstream report.

Split from `TASK-50` (Rust edition).

## History

- 2026-12-17T18:46:09Z intrepid-amber-dormouse → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-VQ8MZ8
