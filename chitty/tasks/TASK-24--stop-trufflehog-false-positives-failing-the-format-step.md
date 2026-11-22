---
title: Stop trufflehog false positives failing the format step
status: backlog
created: 2026-11-22
---

## Description

Seen from `echonomicon` with `taidy` 0.1.2 and `trufflehog` 3.95.9. The `trufflehog` step reports `Found verified result` with `Detector Type: Lob` for test function names such as `test_home_page_reports_malformed_library`, and exits non-zero, so `make format` and `mate check` fail. Reproduce: `git archive main | tar -x -C <dir>` from `echonomicon`, then `taidy .` in `<dir>` exits 183 with 18 hits, in `tests/test_cli.py`, `tests/test_web.py`, `tests/test_transcriber.py`, `tests/test_podcast_feed.py` and a task file. A real clone of the same commit exits 0. In a checkout, the hit appears when the latest commit touches such a line, so an agent adding a nearby test can hit it, and is likely to rename tests to get past it. Two things to decide: how to stop identifiers matching (for example excluding the detector, or an allowlist), and whether a directory with no `.git` should be scanned in full when a checkout scans only the latest commit. Worth checking separately why these are labelled verified, as I did not investigate that, and whether verification sends these strings to the Lob API. Workaround: `echonomicon` `AGENTS.md` tells agents to treat hits on test names as false positives.

## Notes

Suggestion origin: echonomicon

## History

- 2026-11-22T11:05:03Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:03Z jolly-maroon-jay: changed notes
