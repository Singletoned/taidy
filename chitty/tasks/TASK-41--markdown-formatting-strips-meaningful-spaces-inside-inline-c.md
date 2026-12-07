---
title: Markdown formatting strips meaningful spaces inside inline code
status: dropped
created: 2026-12-07
---

## Description

Running 'taidy .' in shelfpath (via make check) rewrote a chitty ticket criterion: inline code `new.person@example.test` (deliberate leading/trailing spaces, testing email trimming) became `new.person@example.test`, silently changing the meaning of the acceptance criterion. CommonMark strips one space each side only when both are present, but the content still differs from the unpadded form in intent; a formatter should never alter code span contents. Fix: leave inline code spans untouched.

## Notes

### 2026-12-07T22:20:23Z intrepid-jade-jay

Suggestion origin: shelfpath

## Summary

Duplicate of `TASK-40`, which now covers warning when Markdown formatting will strip code-span padding.

## History

- 2026-12-07T22:20:22Z intrepid-jade-jay → backlog
- 2026-12-07T22:20:23Z intrepid-jade-jay: changed notes
- 2026-12-07T22:57:20Z intrepid-jade-jay: changed summary
- 2026-12-07T22:57:20Z intrepid-jade-jay backlog → dropped
