---
title: "`make bootstrap-pins` refreshes pins"
status: todo
labels:
  - epic:verified-bootstrap
  - security
depends_on:
  - TASK-37
created: 2026-12-05
moved_from: TASK-GJK2W4
---

## Description

`taidy/bootstrap_pins.py` (from `TASK-37`) stores the pinned uv version and one asset name and SHA256 per platform. Updating it by hand means fetching four checksum files and editing hashes, which is slow and easy to get wrong. Add a script so a version bump is one command and a reviewed diff.

### What to build

`scripts/update_bootstrap_pins.py` (new directory), standard library only. A new `.PHONY` Makefile target `bootstrap-pins` (`## Update pinned bootstrap versions and hashes.`), with no arguments, runs it with `uv run python`.

- `PINS_PATH`: module constant, the path of `taidy/bootstrap_pins.py`.
- `fetch_text(url: str) -> str`: the only network function, using `urllib.request`.
- `parse_checksums(text: str) -> dict[str, str]`: reads `<64 lowercase hex chars>  <file name>` lines, the format of uv's `.sha256` files and Node's `SHASUMS256.txt`. Skip lines that are empty or only whitespace. Raise `ValueError` naming any other line that does not match.
- `render_pins(version: str, archives: dict[tuple[str, str], tuple[str, str]]) -> str`: the full source of `taidy/bootstrap_pins.py` in the shape `TASK-37` fixes, writing values with `repr`. It starts with a comment saying `make bootstrap-pins` generates the file and it should not be edited by hand.
- `main()`: read the latest version from `tag_name` in `https://api.github.com/repos/astral-sh/uv/releases/latest`. For each platform in the current `UV_ARCHIVES` (load it with `ast.literal_eval`, not import), keep the asset name and fetch `https://github.com/astral-sh/uv/releases/download/<version>/<asset>.sha256`. Then write `PINS_PATH` with `render_pins` and print the old and new versions. On any error, exit non-zero with the error and do not write the file.

Stub `parse_checksums` and `render_pins` with `NotImplementedError` first. Tests import the script the way `tests/unit/test_adapter_inventory.py` reaches the repository root, by putting it on `sys.path`.

Out of scope: Node pins (the Node ticket extends this script); running it in CI; pinning anything other than the latest release.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/unit/test_update_bootstrap_pins.py::TestPins::test_render_round_trip`: for any version string and any lowercase hex hashes and asset names on the four platform keys of `taidy/bootstrap_pins.py`, applying `ast.literal_eval` to the `UV_VERSION` and `UV_ARCHIVES` assignments in `render_pins(version, archives)` gives back the same values. Fails against the stub.
- [ ] New Hypothesis property test `tests/unit/test_update_bootstrap_pins.py::TestPins::test_parse_checksum_lines`: for any unique, non-empty file names without whitespace and any lowercase 64-character hex hashes, written as `<hash>  <name>` lines with blank lines between them and with or without a trailing newline, `parse_checksums` returns exactly that mapping. A line that does not match raises `ValueError` naming the line. Fails against the stub.
- [ ] Tests in `tests/unit/test_update_bootstrap_pins.py::TestPins`, patching `fetch_text` and `PINS_PATH` (pointed at a temporary copy of `taidy/bootstrap_pins.py`): `test_main_rewrites_pins` feeds a release with a new `tag_name` and `.sha256` texts, and `main()` rewrites the copy with that version and those hashes. `test_missing_hash_leaves_pins` makes one `.sha256` fetch raise, and `main()` exits non-zero with the copy byte-for-byte unchanged. `make bootstrap-pins` is listed by `mate --list`. `make test`, `make typecheck` and `make format` pass.

## History

- 2026-12-05T10:25:47Z sunny-ginger-crane → planning
- 2026-12-05T10:25:57Z sunny-ginger-crane planning → cold-read
- 2026-12-05T10:28:03Z sunny-ginger-crane: changed description, acceptance criteria
- 2026-12-05T10:28:03Z sunny-ginger-crane cold-read → planning
- 2026-12-05T10:28:06Z sunny-ginger-crane planning → todo
- 2026-12-05T10:28:16Z sunny-ginger-crane: renumbered from TASK-GJK2W4
