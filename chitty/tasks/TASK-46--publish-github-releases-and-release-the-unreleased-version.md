---
title: Publish GitHub Releases and release the unreleased version
status: backlog
labels:
  - epic:public-face
  - release
  - owner:human
created: 2026-12-17
moved_from: TASK-GW4JNX
---

## Description

Context: Ed promotes this repository on his CV, so its GitHub page is what recruiters and hiring engineers see. It needs to look like a solid, maintained open-source project. Found in a review of github.com/singletoned on 2026-12-17. A standard public-project checklist is being written in chitty; follow it once it exists.

There are no GitHub Releases. PyPI has taidy 0.1.0 while pyproject.toml is 0.1.3. Release the current version and have the publish workflow create a GitHub Release with CHANGELOG notes.

## Notes

### 2026-12-17T18:44:45Z intrepid-amber-dormouse

Suggestion origin: /Users/singletoned/src/singletoned/cv

### 2026-12-17T18:46:07Z intrepid-amber-dormouse

Triage (2026-12-17): no Git tags or GitHub Releases exist; PyPI has only 0.1.0 while `pyproject.toml` is 0.1.3. Publishing is a human action. It waits on Ed's answer to the open question in `TASK-13`'s notes: is this release exempt from `RELEASE_READINESS_PLAN.md` (verified bootstrap, release CI gates), or must `epic:verified-bootstrap` and `TASK-22` land first? Having the publish workflow create a GitHub Release with CHANGELOG notes belongs in `TASK-22`.

### 2026-12-17T18:48:41Z intrepid-amber-dormouse

Decided 2026-12-17 (Ed): release 0.1.3 now. It is exempt from the `RELEASE_READINESS_PLAN.md` gates (verified bootstrap, release CI); record the exemption in the changelog. It does not wait on `epic:verified-bootstrap` or `TASK-22`.

## History

- 2026-12-17T18:44:45Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:45Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:46:07Z intrepid-amber-dormouse: changed labels, owner, notes
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-GW4JNX
- 2026-12-17T18:48:41Z intrepid-amber-dormouse: changed notes
