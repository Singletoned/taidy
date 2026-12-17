---
title: Failed run leaves partial formatting changes
status: backlog
labels:
  - formatting
created: 2026-12-17
moved_from: TASK-NBJT6K
---

## Description

Found in make-mate on 2026-12-15 and filed separately by two runner agents: when one file fails to format (there, `rustfmt` on a 2024 crate, `TASK-50`), `taidy` has already rewritten the other files, so a failed run leaves partial changes and agents read them as unexpected edits.

Options to decide when planning: check all files before writing any, or keep the current behaviour and print clearly which files were changed before the failure. The second is cheaper and probably enough.

Split from `TASK-50`.

## History

- 2026-12-17T18:46:10Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-NBJT6K
