---
title: Prepare the current Taidy release for publication
status: done
labels:
  - release
priority: high
depends_on:
  - TASK-24
created: 2026-11-13
---

## Description

Make the current Taidy repository ready for a versioned PyPI release that downstream projects can declare as a development dependency. Confirm the current implementation, with TruffleHog removed (`TASK-24`), is the intended release content; choose and apply the next version consistently; update release-facing documentation and changelog; run the project's required checks and packaging validation; and produce the exact publish commands and artifacts for human approval. Do not publish to PyPI or push a remote without explicit approval.

The release must not silently ship a package that ignores explicit paths, mishandles `CLAUDE.md` symlinks, or still runs TruffleHog. Verify the built wheel and source distribution in a clean environment using the installed console script.

Property testing: no new property test is required for the release mechanics; this ticket is a fixed release checklist and external-package verification task. Existing property/regression coverage from implementation tickets must pass.

## Acceptance Criteria

- [x] The package version, changelog, and user-facing release metadata agree, the source distribution and wheel build successfully, and a clean-environment install exposes `taidy`.
- [x] The full project check suite passes, including formatter, linter, typecheck, unit tests and Docker tests, and the built package contains no TruffleHog code (`TASK-24`).
- [x] A release note records the exact artifacts, checks, and publish commands; no publish or remote push occurs as part of the ticket.

## Plan

Apply the maintainer decision to the readiness plan and bootstrap documentation; rebuild and verify both distributions, rerun release checks, and record exact artifacts and manual publication instructions for review.

## Notes

This ticket is preparation only. A human must approve publication after the artifacts and checks are reviewed.

Merged from `TASK-25` (echonomicon suggestion): echonomicon `TASK-42` waits on this release to put `taidy` in its `dev` extra. PyPI 0.1.0 prints `No supported files provided` on `taidy .`; GitHub `main` at `87a0ea5` (0.1.2) exits 2 on a `CLAUDE.md` symlink. The release must include the symlink fix and a version bump so local and published 0.1.2 do not differ.

### 2026-12-04T23:04:45Z witty-pearl-adder

Decided: release version -> 0.1.3, because 0.1.2 exists in the repository and the next patch distinguishes the symlink fix; PyPI currently lists only 0.1.0.

### 2026-12-04T23:07:31Z witty-pearl-adder

Planning issue: `RELEASE_READINESS_PLAN.md` step 1 explicitly requires pinned, verified bootstrap downloads before the first public release, and `README.md` repeats that promise. The current implementation still downloads and executes unverified installer scripts, while this ticket asks to prepare the current implementation for release. Steps 4 and 5 also require release CI gates and verified supply chain; `.github/workflows/publish.yml` currently runs only smoke tests and rewrites version fields from the tag. Please decide whether this release is explicitly exempt from those release-readiness commitments, or whether the bootstrap and release CI work must land first. Do not publish without resolving that conflict.

Partial work committed as `807cc50`: version 0.1.3 and changelog. `make format`, `make check`, `make typecheck`, `make test-docker` (31 tests) and `make dist` passed; mypy warns Python 3.8 is unsupported by the installed mypy. Both distributions were independently installed in clean Python 3.13 virtual environments: the console script reported 0.1.3, processed an explicit Python path with a fake Ruff, handled a directory and skipped a `CLAUDE.md` symlink without changing its target; fake TruffleHog was not run and installed Python code contained no TruffleHog. Build artifacts are local and ignored: `dist/taidy-0.1.3-py3-none-any.whl` SHA256 `9d4d769572773687fdf4895ba6210dee5bb3960f458ac2175501d478d5dd37a6`; `dist/taidy-0.1.3.tar.gz` SHA256 `064b32d11a1362b5ab9b76325151dd19e84260fdf540fc3bc532b3dd1efc653d`. No publication or push occurred. The first verification loop lost uv from PATH after testing the wheel; the source check was rerun successfully separately.

### 2026-12-04T23:07:41Z witty-pearl-adder

Planning decision needed: release-readiness plan and README require verified bootstrap before public release, while this ticket asks to ship the current unverified bootstrap; release CI also falls short of the documented release gate. See preceding note for evidence, options and completed verification.

### 2026-12-05T10:19:34Z sunny-ginger-crane

Decided 2026-12-05 (maintainer): 1A. Release 0.1.3 now, without the verified bootstrap downloads or the release CI gates. Before review, edit `RELEASE_READINESS_PLAN.md` (steps 1, 4 and 5) and the `README.md` Bootstrap section so they no longer promise either before the first public release; they become later work. Then send this ticket to review. Publishing still needs explicit approval.

### 2026-12-05T10:25:01Z honest-quartz-heron

The repository-wide formatter changed chitty.toml mechanically; restored that prohibited ticket-branch change immediately. The new build supersedes the hashes in the earlier note because README release metadata changed.

### 2026-12-05T10:27:38Z nimble-lilac-zander

Reviewed: release preparation passes; publication remains subject to approval.
1: pass - versions and changelog agree on 0.1.3; uv build succeeded and both distributions installed in separate clean environments with taidy --version reporting 0.1.3. Installed release artifacts processed explicit paths and directories and preserved a CLAUDE.md symlink target with a fake Ruff.
2: pass - make format, make check, make typecheck and make test-docker passed (32 Docker tests); mypy warns its installed version does not support the configured Python 3.8 target. Inspected Python files in both release archives for TruffleHog and confirmed a fake TruffleHog was not invoked by either installed distribution.
3: pass - summary records artifact hashes, checks and approval-gated publish commands; shasum -a 256 dist/\* matched both hashes. No publish or push was performed in review.

### 2026-12-17T18:48:41Z intrepid-amber-dormouse

Answered 2026-12-17 (Ed): 0.1.3 is exempt from the release-readiness gates and ships now; see `TASK-46`.

## Summary

Prepared Taidy 0.1.3 for review; publication and remote push still require explicit approval. The maintainer deferred verified bootstrap downloads and full release CI gates; README and the readiness plan disclose this. Bootstrap currently executes unverified remote scripts.

Release artifacts (local, ignored `dist/`; SHA-256):

- `dist/taidy-0.1.3-py3-none-any.whl`: `4e0a1f3083aaa74ab5d1a70467b346eff318721e492cd10ef3ef6d35fee288a9`
- `dist/taidy-0.1.3.tar.gz`: `767a367b1f58032934a94710284f99a99d59980159d42a154031d0a1d8b2af54`

Checks: `make format`, `make check` (unit, integration and lint), `make typecheck`, `make test-docker` (32 tests) and `make dist` passed. Mypy warns its installed version no longer supports the configured Python 3.8 target. Each distribution was installed in a separate clean Python 3.13 environment: the console script reported 0.1.3, invoked a fake Ruff on an explicit Python path and a directory, left a CLAUDE.md symlink target unchanged, and did not invoke fake TruffleHog; installed Python source contains no TruffleHog.

After explicit approval, verify the hashes above and publish these exact files using PyPI credentials:

```sh
shasum -a 256 dist/taidy-0.1.3-py3-none-any.whl \
  dist/taidy-0.1.3.tar.gz
uv publish dist/taidy-0.1.3-py3-none-any.whl \
  dist/taidy-0.1.3.tar.gz
```

Do not also publish a GitHub release without accounting for its automatic PyPI workflow: that workflow rebuilds artifacts and would attempt a second upload. No publication or remote push was performed.

## History

- 2026-11-13T17:50:39Z tidy-navy-dormouse → backlog
- 2026-11-22T11:05:53Z jolly-maroon-jay: changed notes
- 2026-11-22T11:22:05Z jolly-maroon-jay: changed dependencies, description, acceptance criteria
- 2026-12-04T22:47:50Z jolly-zinc-zander backlog → todo
- 2026-12-04T23:04:14Z witty-pearl-adder todo → doing
- 2026-12-04T23:04:39Z witty-pearl-adder: wrote the plan
- 2026-12-04T23:04:45Z witty-pearl-adder: changed notes
- 2026-12-04T23:07:31Z witty-pearl-adder: changed notes
- 2026-12-04T23:07:41Z witty-pearl-adder: changed owner, notes
- 2026-12-04T23:07:41Z witty-pearl-adder doing → to-plan
- 2026-12-05T10:19:34Z sunny-ginger-crane: changed notes
- 2026-12-05T10:19:34Z sunny-ginger-crane to-plan → todo
- 2026-12-05T10:23:18Z honest-quartz-heron todo → doing
- 2026-12-05T10:23:39Z honest-quartz-heron: wrote the plan
- 2026-12-05T10:25:00Z honest-quartz-heron: changed summary
- 2026-12-05T10:25:01Z honest-quartz-heron: changed notes
- 2026-12-05T10:25:13Z honest-quartz-heron: changed owner
- 2026-12-05T10:25:13Z honest-quartz-heron doing → review
- 2026-12-05T10:27:38Z nimble-lilac-zander: changed notes; ticked acceptance criteria
- 2026-12-05T10:27:38Z nimble-lilac-zander review → done
- 2026-12-17T18:48:41Z intrepid-amber-dormouse: changed notes
