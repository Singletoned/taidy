---
title: "Makefile: keep the final newline on format"
status: planning
labels:
  - formatting
  - owner:plan-loop
priority: high
created: 2026-12-17
moved_from: TASK-VQ8MZ8
---

## Description

Found in make-mate on 2026-12-15: after `taidy` formatted `Makefile` and `tests/fixtures/*/Makefile`, Git showed `\ No newline at end of file`. Makefiles are formatted by `mbake format` (the `makefile` entry in `taidy/cli.py`), so `mbake` probably strips the final newline. POSIX text files, and some `make` versions, need one.

Wanted: formatting a Makefile that ends with a newline leaves it ending with exactly one newline. Planning should first reproduce with the `mbake` version taidy installs, then decide between an `mbake` option, a post-format fix in taidy, or an upstream report.

Split from `TASK-50` (Rust edition).

## Notes

### 2026-12-17T20:44:39Z intrepid-amber-dormouse

Reported twice more from make-mate on 2026-12-17: `make format` stripped the final newline from `Makefile`, `tests/fixtures/basic/Makefile` and `tests/fixtures/phony-filter/Makefile` (make-mate commit `b1cfc8f`), so every format run adds noise to unrelated diffs.

## History

- 2026-12-17T18:46:09Z intrepid-amber-dormouse → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-VQ8MZ8
- 2026-12-17T20:44:39Z intrepid-amber-dormouse: changed priority, notes
- 2026-12-17T20:48:26Z plan-loop: changed owner
- 2026-12-17T20:48:26Z plan-loop to-plan → planning
