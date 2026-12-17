---
title: "Move root docs to `docs/`: planning docs and Docker guide"
status: todo
labels:
  - epic:public-face
created: 2026-12-17
moved_from: TASK-NX63J4
---

## Description

The repository root shows four Markdown files beside the code: `PROJECT.md` (product brief), `LONG_TERM_DESIGN_PLAN.md`, `RELEASE_READINESS_PLAN.md` and `DOCKER.md` (Docker usage guide). This repository is linked from the maintainer's CV, so its GitHub page should look like a tidy open-source project: the root should show the README, `LICENSE`, `CHANGELOG.md`, agent guidance, build files and code.

Move the four files with `git mv` (so history follows them) into a new `docs/` folder, with lowercase kebab-case names:

- `DOCKER.md` → `docs/docker.md`
- `PROJECT.md` → `docs/project.md`
- `LONG_TERM_DESIGN_PLAN.md` → `docs/long-term-design-plan.md`
- `RELEASE_READINESS_PLAN.md` → `docs/release-readiness-plan.md`

Move all four rather than deleting the plans: `RELEASE_READINESS_PLAN.md` still has open steps 4–6, and deciding whether each long-term item is finished is separate work.

Update every link or path to these files in tracked files outside `chitty/`: today that is `README.md` (the `DOCKER.md` link near line 68), `PROJECT.md` (names `RELEASE_READINESS_PLAN.md`) and `RELEASE_READINESS_PLAN.md` (names `PROJECT.md`). Relative links between files in `docs/` must resolve from `docs/`.

No property test: this moves a fixed set of four files, checked by the commands below.

Out of scope:

- Changing the content of the moved files, beyond the path fixes above.
- Chitty ticket text. Open tickets (`TASK-1`, `TASK-32`, `TASK-39`, `TASK-47`) and archives name the old paths; their workers will find the moved files.
- `AGENTS.md`, `CLAUDE.md`, `CHANGELOG.md`, `LICENSE` and `README.md` stay at the root.

## Acceptance Criteria

- [ ] `git ls-files PROJECT.md LONG_TERM_DESIGN_PLAN.md RELEASE_READINESS_PLAN.md DOCKER.md` prints nothing, and `git ls-files docs` lists the four new files.
- [ ] `git grep -n -E 'PROJECT\.md|LONG_TERM_DESIGN_PLAN|RELEASE_READINESS_PLAN|DOCKER\.md' -- ':!chitty'` prints nothing, and the README's Docker link points at `docs/docker.md`.
- [ ] `make format` and `make test` pass.

## History

- 2026-12-17T18:44:49Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:49Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:49Z intrepid-amber-dormouse: changed labels
- 2026-12-17T18:45:49Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-NX63J4
- 2026-12-17T21:03:24Z plan-loop: changed owner
- 2026-12-17T21:03:24Z plan-loop to-plan → planning
- 2026-12-17T21:04:23Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T21:04:28Z plan-loop planning → cold-read
- 2026-12-17T21:04:56Z plan-loop: cold read
- 2026-12-17T21:04:57Z plan-loop cold-read → planning
- 2026-12-17T21:05:02Z plan-loop: changed description
- 2026-12-17T21:05:02Z plan-loop planning → to-approve
- 2026-12-17T21:05:16Z plan-loop: changed owner
- 2026-12-17T21:19:26Z human to-approve → todo
