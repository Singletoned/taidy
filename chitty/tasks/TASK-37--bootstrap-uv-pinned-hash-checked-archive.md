---
title: "Bootstrap uv: pinned, hash-checked archive"
status: todo
labels:
  - epic:verified-bootstrap
  - security
depends_on:
  - TASK-13
created: 2026-12-05
moved_from: TASK-BSP24N
---

## Description

`bootstrap_uv` in `taidy/cli.py` pipes `https://astral.sh/uv/install.sh` to `sh`: it installs whatever uv is current that day, from a script Taidy never checks. Replace it with a pinned uv release archive from GitHub, checked against a SHA256 stored in Taidy before anything is extracted. A checksum fetched from the same server catches corruption, not tampering, so the hash must live in Taidy. Do not use pip; uv-made virtual environments have none.

### What to build

All code stays in `taidy/cli.py` except the pins.

- New data-only module `taidy/bootstrap_pins.py`, in exactly this shape, since a later script rewrites it:

  ```python
  UV_VERSION = "0.13.13"
  UV_ARCHIVES = {  # platform key -> (asset name, sha256)
      ("Darwin", "arm64"): ("uv-aarch64-apple-darwin.tar.gz", "9e859ab62a9ad9a37ad8f33bb6982fd1529f1d6cd166355b77eb30fec703a5e5"),
      ("Darwin", "x86_64"): ("uv-x86_64-apple-darwin.tar.gz", "3d03adbdd9f943190a6cc21042396d084f5389a2f2fdeea947616ed8f39d90f5"),
      ("Linux", "arm64"): ("uv-aarch64-unknown-linux-musl.tar.gz", "f6eab0649a3544e687ef5ecacac27130054fbbb53251f9bc97302bd10cd95fbe"),
      ("Linux", "x86_64"): ("uv-x86_64-unknown-linux-musl.tar.gz", "926d1122d4033fc7ff0d710d65430d98fdb2fad1fd527ee7fb78ad244910a271"),
  }
  ```

  The hashes match the release's published `.sha256` files. The static musl builds run on glibc too. The URL is `https://github.com/astral-sh/uv/releases/download/<UV_VERSION>/<asset>`. Binaries sit in the archive under the asset name without `.tar.gz`.

- Platform key: `(platform.system(), platform.machine())`, normalising `aarch64` to `arm64` and `amd64` to `x86_64`.
- `install_verified_archive(archive: Path, sha256: str, destination: Path) -> None`, stubbed first with `NotImplementedError`. Check the hash before opening the archive; on a mismatch raise `RuntimeError` naming both hashes. On a match, extract with `tarfile` (Python 3.8 compatible) into a temporary directory beside `destination` and rename it into place.
- `bootstrap_uv()`: if `<cache>/uv/<UV_VERSION>/bin/uv` exists, report it and return `False`. Otherwise look up the pin, raising `RuntimeError` naming system and machine when there is none. Download the archive to a file through a new `_download_to(url: str, destination: Path) -> None` (curl or wget, like `_download`, and like it not unit-tested), verify and extract it, and put `uv` and `uvx` in `<cache>/uv/<UV_VERSION>/bin/`. `_add_bootstrapped_paths` adds that directory instead of `<cache>/uv/bin`.

Out of scope: moving bootstrap code to its own module; Node and nvm (the nvm `install.sh` download stays); the pin-refresh script; Windows; other platforms; the `README.md` line suggesting users install uv with its own script.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/unit/test_bootstrap.py::TestVerifiedArchive::test_installs_only_matching_hash`: for any flat archive (file names from `[a-z]{1,8}`, any bytes) and a pin hash that either matches the archive or differs from it, `install_verified_archive` extracts exactly those files to the destination on a match. On a mismatch it raises `RuntimeError` naming both hashes, never calls `tarfile.open`, and creates nothing beside the destination. Fails against the stub.
- [ ] New tests in `tests/unit/test_bootstrap.py::TestBootstrapUv`, with `XDG_CACHE_HOME` set to a temporary directory, `platform.system` and `platform.machine` patched, and `taidy.cli._download_to` patched to record its URL and copy a locally built `uv-x86_64-unknown-linux-musl.tar.gz` (holding `uv-x86_64-unknown-linux-musl/uv` and `uvx`, mode `0o755`). `test_installs_pinned_uv`, for machine `x86_64` and `amd64`, with the `("Linux", "x86_64")` pin patched to the archive's hash: `bootstrap_uv()` requests the pinned version and asset URL, leaves `uv` and `uvx` in `<XDG_CACHE_HOME>/taidy/uv/<UV_VERSION>/bin/` passing `os.access(path, os.X_OK)`, and never calls `subprocess.run` with `["sh"]`; a second call returns `False` without downloading; `_add_bootstrapped_paths()` then puts that directory on `PATH`. `test_rejects_wrong_hash`: with the real pin, `bootstrap_uv()` raises `RuntimeError` and no `uv` exists under `<XDG_CACHE_HOME>/taidy/uv/`. `test_unpinned_platform`: `("Linux", "riscv64")` raises `RuntimeError` naming both values. Each fails before the change.
- [ ] No `astral.sh` URL remains in `taidy/`. The `README.md` Bootstrap section says uv comes from a pinned, hash-checked release archive and Node still comes from the unverified nvm installer script. `make test`, `make typecheck` and `make format` pass.

## History

- 2026-12-05T10:25:18Z sunny-ginger-crane → planning
- 2026-12-05T10:25:56Z sunny-ginger-crane planning → cold-read
- 2026-12-05T10:26:11Z sunny-ginger-crane: changed description
- 2026-12-05T10:27:46Z sunny-ginger-crane: changed description, acceptance criteria
- 2026-12-05T10:27:46Z sunny-ginger-crane cold-read → planning
- 2026-12-05T10:28:04Z sunny-ginger-crane planning → todo
- 2026-12-05T10:28:16Z sunny-ginger-crane: renumbered from TASK-BSP24N
- 2026-12-05T10:52:14Z friendly-yellow-urchin todo → doing
- 2026-12-05T10:52:47Z friendly-yellow-urchin: changed notes
- 2026-12-05T10:52:54Z friendly-yellow-urchin: changed owner, notes
- 2026-12-05T10:52:54Z friendly-yellow-urchin doing → to-plan
- 2026-12-17T20:50:45Z plan-loop: changed owner
- 2026-12-17T20:50:45Z plan-loop to-plan → planning
- 2026-12-17T20:51:46Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T20:51:51Z plan-loop planning → cold-read
- 2026-12-17T20:52:29Z plan-loop: cold read
- 2026-12-17T20:52:31Z plan-loop cold-read → planning
- 2026-12-17T20:52:50Z plan-loop: changed description, acceptance criteria
- 2026-12-17T20:52:53Z plan-loop planning → cold-read
- 2026-12-17T20:53:21Z plan-loop: cold read
- 2026-12-17T20:53:23Z plan-loop cold-read → planning
- 2026-12-17T20:53:46Z plan-loop: changed description, acceptance criteria
- 2026-12-17T20:53:48Z plan-loop planning → cold-read
- 2026-12-17T20:54:25Z plan-loop: cold read
- 2026-12-17T20:54:26Z plan-loop cold-read → planning
- 2026-12-17T20:54:33Z plan-loop: changed description
- 2026-12-17T20:54:34Z plan-loop planning → cold-read
- 2026-12-17T20:55:06Z plan-loop: cold read
- 2026-12-17T20:55:07Z plan-loop cold-read → planning
- 2026-12-17T20:55:11Z plan-loop planning → to-approve
- 2026-12-17T20:55:39Z plan-loop: changed owner
- 2026-12-17T21:18:58Z human to-approve → todo
