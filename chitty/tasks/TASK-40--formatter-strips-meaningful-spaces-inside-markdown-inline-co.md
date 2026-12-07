---
title: Formatter strips meaningful spaces inside Markdown inline code
status: planning
created: 2026-12-07
---

## Description

When shelfpath's `make check` runs `taidy format`, it rewrites this line in `chitty/tasks/TASK-10--let-a-shelf-owner-share-it-with-any-email-address-and-remove.md`:

```
-(`New.Person@Example.Test`, ` new.person@example.test `, the same form twice)
+(`New.Person@Example.Test`, `new.person@example.test`, the same form twice)
```

The leading and trailing spaces inside the code span are the test case: the address padded with whitespace. Stripping them changes the ticket's meaning, so a formatter must never do it. CommonMark already defines how such spans render (it strips one space from each end only when both ends have one), so the source should be left exactly as written. It happens on every run, so every `make check` brings the change back and an agent has to undo it by hand.

## Notes

### 2026-12-07T22:20:22Z intrepid-jade-jay

Suggestion origin: shelfpath

## History

- 2026-12-07T22:20:21Z intrepid-jade-jay → backlog
- 2026-12-07T22:20:22Z intrepid-jade-jay: changed notes
- 2026-12-07T22:55:52Z intrepid-jade-jay backlog → planning
