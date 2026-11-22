---
title: Pin trufflehog to a release with the Lob false-positive fix
status: backlog
labels:
  - security
created: 2026-11-22
---

## Description

Echonomicon saw trufflehog 3.95.9 report test names such as `test_home_page_reports_malformed_library` as verified Lob secrets, failing `make format`. Trufflehog fixed the Lob detector regex in v3.97.0 (PR 5188, "fix false positives"); the latest release is v3.100.0 (2026-11-19). Taidy pins older releases: v3.63.7 in `Dockerfile` (line 82) and v3.89.2 in the `python311-trufflehog` test image (`tests/docker_tests/base.py:49`). Pin both to v3.100.0.

Add a Docker test that the real image reports trufflehog 3.100.0, and one that `lint` on a sample file holding `test_home_page_reports_malformed_library` passes in the image. Run the sample test against the old pin first and record in a note whether it reproduces the false positive. Verification needs the network, so it may not reproduce offline; if not, the version assertion is the regression evidence.

Out of scope: the trufflehog a user has on the host (taidy uses whatever is on `PATH`); turning off verification; allowlists.

## Acceptance Criteria

- [ ] `Dockerfile` and `tests/docker_tests/base.py` both pin trufflehog v3.100.0, and a Docker test asserts `trufflehog --version` in the real image reports `3.100.0`. It fails against the old `Dockerfile`.
- [ ] A Docker test runs `lint` in the real image on a sample file containing `test_home_page_reports_malformed_library` and asserts exit 0 with no trufflehog finding; a note records whether it failed with v3.63.7. The review note quotes `make test-docker` showing both tests passing.

## Notes

Suggestion origin: echonomicon

Confirmed 2026-11-22: `_get_trufflehog_command` (`taidy/cli.py:648`) passes no `--no-verification` and no `--results` filter, so trufflehog verifies by default: it sends candidate strings to each detector vendor API (here Lob). Git mode uses `--max-depth=1`, which explains why a checkout only flags lines touched by the latest commit while an extracted archive (filesystem mode) scans everything.

## History

- 2026-11-22T11:05:03Z jolly-maroon-jay → backlog
- 2026-11-22T11:05:03Z jolly-maroon-jay: changed notes
- 2026-11-22T11:06:42Z jolly-maroon-jay: changed labels, notes
- 2026-11-22T11:15:15Z jolly-maroon-jay: changed title, description, acceptance criteria
