---
title: "Docker workflow: lowercase image name, test built image"
status: todo
labels:
  - epic:public-face
  - ci
priority: high
created: 2026-12-17
moved_from: TASK-BQK4DX
---

## Description

`Build and Publish Docker Image` (`.github/workflows/docker-publish.yml`) has failed on every run since 2026-06, so the GitHub repo page shows a red cross. Ed promotes this repo on his CV.

Cause, from the 2026-12-17 run: the test step builds `IMAGE_TAG` from `${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:latest`, where `IMAGE_NAME` is `github.repository`. That holds capitals (`Singletoned/taidy`, before the rename `Singletoned/tAIdy`), so `docker run` stops with `invalid reference format: repository name ... must be lowercase` (exit 125). The step also runs `:latest` from the registry, not the image this run built: on pull requests nothing is pushed, and on other refs `:latest` is an older image.

Wanted:

- Image references use the lowercase repository name.
- The test step runs against the image this run built (for example a single-platform image loaded into the runner), before anything is pushed, so a build whose smoke checks fail is not pushed. The required smoke checks are `--version`, `--help`, and the tool health check, which must actually run its shell (today it passes `/bin/sh -c` to the `python3 -m taidy` entrypoint from the `Dockerfile`, so it needs `--entrypoint`). The sample-file runs that end in `|| true` stay as they are. Pull requests build and test but do not push, as now.
- Testing the `linux/amd64` build is enough; the `linux/arm64` image is built from the same `Dockerfile` and pushed with it untested, as today.
- Actions move to releases that run on Node 24, which removes the Node 20 deprecation warnings. Check each release's `action.yml` for `runs.using: node24`.

Out of scope: when images are built or tagged (`TASK-22` owns gating versioned images on release checks), build time, and the image contents. The check workflow for tests is `TASK-57`. Confirming a green run on GitHub needs a push, so it is the human ticket `TASK-56`.

## Acceptance Criteria

- [ ] `actionlint .github/workflows/docker-publish.yml` passes, and every action the workflow uses is a release that runs on Node 24.
- [ ] The test step uses the tag of a runner-platform (`linux/amd64`) image built and loaded earlier in the same job, the image name is lowercase, and the multi-platform push comes after the test step. Show it by quoting those workflow steps in the review note, and by running the test commands locally against an image built from the `Dockerfile` with the same kind of tag.

## History

- 2026-12-17T18:44:47Z intrepid-amber-dormouse → backlog
- 2026-12-17T18:44:47Z intrepid-amber-dormouse: changed notes
- 2026-12-17T18:45:48Z intrepid-amber-dormouse: changed labels, priority, notes
- 2026-12-17T18:45:48Z intrepid-amber-dormouse backlog → to-plan
- 2026-12-17T18:46:14Z intrepid-amber-dormouse: renumbered from TASK-BQK4DX
- 2026-12-17T18:48:52Z intrepid-amber-dormouse to-plan → planning
- 2026-12-17T18:50:58Z intrepid-amber-dormouse: replaced notes; changed title, labels, description, acceptance criteria
- 2026-12-17T18:51:08Z intrepid-amber-dormouse: changed description
- 2026-12-17T18:51:34Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:51:59Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:51:59Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:52:25Z intrepid-amber-dormouse: changed description, acceptance criteria
- 2026-12-17T18:52:30Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:52:47Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:52:47Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:53:16Z intrepid-amber-dormouse: changed description
- 2026-12-17T18:53:21Z intrepid-amber-dormouse planning → cold-read
- 2026-12-17T18:53:42Z intrepid-amber-dormouse: cold read
- 2026-12-17T18:53:43Z intrepid-amber-dormouse cold-read → planning
- 2026-12-17T18:55:55Z intrepid-amber-dormouse planning → todo
