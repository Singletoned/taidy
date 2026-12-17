---
title: "Docker workflow: lowercase image name, test built image"
status: done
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

- [x] `actionlint .github/workflows/docker-publish.yml` passes, and every action the workflow uses is a release that runs on Node 24.
- [x] The test step uses the tag of a runner-platform (`linux/amd64`) image built and loaded earlier in the same job, the image name is lowercase, and the multi-platform push comes after the test step. Show it by quoting those workflow steps in the review note, and by running the test commands locally against an image built from the `Dockerfile` with the same kind of tag.

## Plan

Lowercase the repository via a job step, build and load an amd64 image with a local tag, run existing smoke checks with the shell entrypoint corrected, then push the multi-platform image only after tests. Upgrade each action to a verified Node 24 release and validate actionlint and a local Docker build and smoke run.

## Notes

### 2026-12-17T21:02:00Z nimble-violet-zander

Decided: use a separate `:smoke-test` local tag -> it is never pushed and cannot collide with the release metadata tags. PRs build and test the amd64 image without the redundant multi-platform build.

Before fix: `docker run --rm ghcr.io/Singletoned/taidy:latest --version` failed with exit 125, lowercase reference error. Running the old shell invocation on the built image exited 0 but printed `Path /bin/sh is a symbolic link, skipping` rather than running the shell. The fixed workflow smoke script ran successfully against `docker build --platform linux/amd64 -t ghcr.io/singletoned/taidy:smoke-task-44 .`; the existing ignored sample formatting check exposed a broken prettier executable, reported separately as suggestion b43b781aa41943b68a6cfcb35054b566.

Review evidence: `actionlint .github/workflows/docker-publish.yml` passes. Checked each release's raw `action.yml`: checkout v6, setup-buildx v4, login v4, metadata v6, build-push v7 all use node24.

Workflow excerpts in order:

```
- name: Set lowercase image name
  run: echo "IMAGE_NAME=${GITHUB_REPOSITORY,,}" >> "$GITHUB_ENV"
- name: Build local smoke-test image
  uses: docker/build-push-action@v7
  with:
    context: .
    platforms: linux/amd64
    load: true
    tags: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:smoke-test
- name: Test Docker image tools and functionality
  run: |
    IMAGE_TAG="${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:smoke-test"
    docker run --rm $IMAGE_TAG --version
    docker run --rm $IMAGE_TAG --help
    docker run --rm --entrypoint /bin/sh $IMAGE_TAG -c '...'
- name: Build and push Docker image
  if: github.event_name != 'pull_request'
  uses: docker/build-push-action@v7
  with:
    platforms: linux/amd64,linux/arm64
    push: true
    tags: ${{ steps.meta.outputs.tags }}
```

### 2026-12-17T21:04:05Z quick-dusky-badger

Reviewed: Local amd64 smoke run passed under emulation; existing broken image tools remain out of scope and were reported separately.
1: pass - `actionlint .github/workflows/docker-publish.yml` passed; fetched each release's `action.yml` and confirmed `runs.using: node24` for checkout v6, setup-buildx v4, login v4, metadata v6 and build-push v7.
2: pass - `docker build --platform linux/amd64 -t ghcr.io/singletoned/taidy:smoke-review-44 .` succeeded; ran the complete workflow test script with that tag under `bash -e` in a temporary directory, yielding `All tests completed successfully!` and the actual tool health output. Ignored sample commands reported the previously noted prettier failure. Workflow excerpts, in order:

```
- name: Set lowercase image name
  run: echo "IMAGE_NAME=${GITHUB_REPOSITORY,,}" >> "$GITHUB_ENV"
- name: Build local smoke-test image
  uses: docker/build-push-action@v7
  with:
    context: .
    platforms: linux/amd64
    load: true
    tags: ${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:smoke-test
- name: Test Docker image tools and functionality
  run: |
    IMAGE_TAG="${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}:smoke-test"
    docker run --rm $IMAGE_TAG --version
    docker run --rm $IMAGE_TAG --help
    docker run --rm --entrypoint /bin/sh $IMAGE_TAG -c '...'
- name: Build and push Docker image
  if: github.event_name != 'pull_request'
  uses: docker/build-push-action@v7
  with:
    platforms: linux/amd64,linux/arm64
    push: true
    tags: ${{ steps.meta.outputs.tags }}
```

## Summary

Lowercased Docker image names, smoke-tested a loaded amd64 image before multi-platform push, and upgraded actions to Node 24 releases. Local Docker smoke run and actionlint passed; existing broken prettier in the image was suggested separately.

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
- 2026-12-17T20:55:56Z nimble-violet-zander todo → doing
- 2026-12-17T20:56:04Z nimble-violet-zander: ran work with agent_command
- 2026-12-17T20:56:19Z nimble-violet-zander: wrote the plan
- 2026-12-17T21:02:00Z nimble-violet-zander: changed notes
- 2026-12-17T21:02:02Z nimble-violet-zander: changed summary
- 2026-12-17T21:02:10Z nimble-violet-zander: changed owner
- 2026-12-17T21:02:10Z nimble-violet-zander doing → review
- 2026-12-17T21:03:27Z quick-dusky-badger: ran review with agent_command
- 2026-12-17T21:04:05Z quick-dusky-badger: changed notes; ticked acceptance criteria
- 2026-12-17T21:04:05Z quick-dusky-badger review → done
