---
title: "Bootstrap Node: pinned archive, no nvm"
status: backlog
labels:
  - epic:verified-bootstrap
  - security
depends_on:
  - TASK-37
  - TASK-38
created: 2026-12-05
moved_from: TASK-W2KWNH
---

## Description

Build only if `TASK-31` (Prettier replacements) keeps at least one Node-based tool. If every Node tool is replaced, drop this ticket and remove Node from bootstrap instead.

`bootstrap_node` (in `taidy/bootstrap.py` after `TASK-37`) runs nvm's install script and then `nvm install --lts`, which installs whatever Node LTS is current that day. Replace it with the same pattern as uv: download a pinned Node release archive from `https://nodejs.org/dist/<version>/node-<version>-<os>-<arch>.tar.gz` and check it with `install_verified_archive` against a hash stored in `taidy/bootstrap_pins.py`.

- Pin the newest LTS release for `darwin-arm64`, `darwin-x64`, `linux-arm64` and `linux-x64`, as `NODE_VERSION` and `NODE_ARCHIVES` in the same shape as `UV_VERSION` and `UV_ARCHIVES`, with the same platform keys. Hashes come from that release's `SHASUMS256.txt`.
- Install the whole archive into `<cache>/node/<NODE_VERSION>/`; `bin/` holds `node`, `npm` and `npx`. The `npm` and `npx` entries are relative symlinks into `lib/`; they must still work after extraction.
- Replace `_find_nvm_node_bin` with a lookup of `<cache>/node/<NODE_VERSION>/bin`. The old `<cache>/nvm` is no longer read or removed.
- Extend `scripts/update_bootstrap_pins.py`: the newest LTS is the first entry in `https://nodejs.org/dist/index.json` whose `lts` field is not `false`. Read hashes from `https://nodejs.org/dist/<version>/SHASUMS256.txt` with `parse_checksums`.

Out of scope: Alpine and other musl systems (Node has no official musl build); Windows; checking `SHASUMS256.txt` signatures, since the hash stored in Taidy already pins the exact archive.

## Acceptance Criteria

- [ ] New test `tests/unit/test_bootstrap.py::TestBootstrapNode::test_installs_pinned_node`: with `XDG_CACHE_HOME` set to a temporary directory, the download patched to copy a locally built `.tar.gz` laid out like a Node release (with `bin/node` and `bin/npm` as a relative symlink), and the pin hash set to that file's hash, `bootstrap_node()` leaves `node`, `npm` and `npx` in `<XDG_CACHE_HOME>/taidy/node/<NODE_VERSION>/bin/`, never runs `sh`, `bash` or nvm, and `_add_bootstrapped_paths()` puts that directory on `PATH`. Fails before the change.
- [ ] `make bootstrap-pins` also refreshes the Node pin to the newest LTS release; `tests/unit/test_update_bootstrap_pins.py::TestPins::test_main_rewrites_pins` covers Node with patched release data. No reference to `nvm` remains in `taidy/`.
- [ ] `README.md` and `RELEASE_READINESS_PLAN.md` step 5 say bootstrap downloads only pinned, hash-checked archives. `make test`, `make typecheck` and `make format` pass.

## History

- 2026-12-05T10:25:47Z sunny-ginger-crane → backlog
- 2026-12-05T10:25:54Z sunny-ginger-crane: changed dependencies
- 2026-12-05T10:28:15Z sunny-ginger-crane: changed description
- 2026-12-05T10:28:16Z sunny-ginger-crane: renumbered from TASK-W2KWNH
