---
title: "Markdown: mdformat in Docker image and tests"
status: todo
labels:
  - formatting
depends_on:
  - TASK-33
created: 2026-12-04
moved_from: TASK-DG7YX6
---

## Description

`TASK-33` switches the `.md` adapter from Prettier to mdformat, using `mdformat` on `PATH` only when its `--version` lists the `mdformat-gfm` and `mdformat-frontmatter` plugins. This ticket makes the Docker image and the Docker tests match.

- `Dockerfile`: add `mdformat`, `mdformat-gfm` and `mdformat-frontmatter` to the existing `pip3 install --target=/opt/python-tools` list. Keep Prettier; other file types still use it. Update `DOCKER.md`.
- `tests/docker_tests/base.py`: add an `mdformat` environment (Python, plus `pip install mdformat mdformat-gfm mdformat-frontmatter`), modelled on the existing ones.
- `tests/docker_tests/test_markdown.py`: move the Markdown tests to the `mdformat` environment and expect `mdformat` in `tools_used`. `test_lint_reports_unformatted_filename` expects Prettier's `[warn] bad.md` line; mdformat prints `Error: File "<absolute path>" is not formatted.` and exits 1, so assert the file name appears in the output instead. Delete `test_root_prettierignore_from_subdirectory`: `.prettierignore` no longer applies to Markdown, and Git-ignore handling is covered elsewhere. Keep `test_no_prettier_reports_unavailable_coverage` on `minimal` (no `uvx` there), renamed to `test_no_mdformat_reports_unavailable_coverage`.

Out of scope: adapter code (in `TASK-33`).

Property testing: none; these are fixed examples run against external tools in containers.

## Acceptance Criteria

- [ ] New test `tests/docker_tests/test_markdown.py::TestMarkdown::test_format_keeps_front_matter_and_list_numbers` formats a file with YAML front matter, a GFM table and an ordered list starting `3.` in the `mdformat` environment: exit 0, `mdformat` in `tools_used`, and the front matter and the `3.` are unchanged.
- [ ] `make test-docker` passes, including `tests/docker_tests/test_docker_build.py::TestDockerBuild::test_docker_image_contains_manifest_tools` (which now needs `mdformat` in the image) and the updated `tests/docker_tests/test_markdown.py`.
- [ ] New test `tests/docker_tests/test_docker_build.py::TestDockerBuild::test_docker_image_mdformat_has_plugins` runs `mdformat --version` in the built image and asserts the output lists `mdformat-gfm` and `mdformat_frontmatter` (with `-` or `_`).

## History

- 2026-12-04T22:57:10Z jolly-zinc-zander → cold-read
- 2026-12-04T22:57:15Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:57:16Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:58:16Z jolly-zinc-zander: changed acceptance criteria
- 2026-12-04T22:58:17Z jolly-zinc-zander cold-read → todo
- 2026-12-04T22:58:24Z jolly-zinc-zander: renumbered from TASK-DG7YX6
