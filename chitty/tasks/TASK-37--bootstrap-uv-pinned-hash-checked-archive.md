---
title: "Bootstrap uv: pinned, hash-checked archive"
status: done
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

- [x] New Hypothesis property test `tests/unit/test_bootstrap.py::TestVerifiedArchive::test_installs_only_matching_hash`: for any flat archive (file names from `[a-z]{1,8}`, any bytes) and a pin hash that either matches the archive or differs from it, `install_verified_archive` extracts exactly those files to the destination on a match. On a mismatch it raises `RuntimeError` naming both hashes, never calls `tarfile.open`, and creates nothing beside the destination. Fails against the stub.
- [x] New tests in `tests/unit/test_bootstrap.py::TestBootstrapUv`, with `XDG_CACHE_HOME` set to a temporary directory, `platform.system` and `platform.machine` patched, and `taidy.cli._download_to` patched to record its URL and copy a locally built `uv-x86_64-unknown-linux-musl.tar.gz` (holding `uv-x86_64-unknown-linux-musl/uv` and `uvx`, mode `0o755`). `test_installs_pinned_uv`, for machine `x86_64` and `amd64`, with the `("Linux", "x86_64")` pin patched to the archive's hash: `bootstrap_uv()` requests the pinned version and asset URL, leaves `uv` and `uvx` in `<XDG_CACHE_HOME>/taidy/uv/<UV_VERSION>/bin/` passing `os.access(path, os.X_OK)`, and never calls `subprocess.run` with `["sh"]`; a second call returns `False` without downloading; `_add_bootstrapped_paths()` then puts that directory on `PATH`. `test_rejects_wrong_hash`: with the real pin, `bootstrap_uv()` raises `RuntimeError` and no `uv` exists under `<XDG_CACHE_HOME>/taidy/uv/`. `test_unpinned_platform`: `("Linux", "riscv64")` raises `RuntimeError` naming both values. Each fails before the change.
- [x] No `astral.sh` URL remains in `taidy/`. The `README.md` Bootstrap section says uv comes from a pinned, hash-checked release archive and Node still comes from the unverified nvm installer script. `make test`, `make typecheck` and `make format` pass.

## Plan

Strengthen the wrong-hash test to require the archive download and both checksum values, demonstrate failure against the old installer, then run the required checks and hand off for review.

## Notes

### 2026-12-17T21:27:26Z witty-hazel-newt

Before implementation, the archive property failed against the NotImplementedError stub on both matching and mismatching hashes; all three bootstrap tests failed against the old installer. The latter two exercised the old installer in temporary cache directories.

### 2026-12-17T21:32:08Z rosy-khaki-badger

Review failed (tests): The wrong-hash test accepts an unrelated installer failure and therefore does not establish hash verification.
1: pass - make test passes; in a detached merge-base checkout with the new tests and a NotImplementedError stub, unittest discover -s tests/unit -p test_bootstrap.py failed for both matching and mismatching cases.
2: fail - In that detached checkout, unittest discover -s tests/unit -p test_bootstrap.py reported test_rejects_wrong_hash as ok against the old installer, with its download replaced by an empty script to avoid network access; the old installer raised RuntimeError because uv was absent. Assert the checksum mismatch (including expected and actual hashes) and that the archive download happened, then demonstrate failure against the old implementation. The install and unpinned-platform tests failed against that checkout and all pass on the branch.
3: pass - rg found no astral.sh in taidy; README describes both installers; make test, make typecheck and make format passed.

### 2026-12-17T21:34:05Z zesty-yellow-crane

Strengthened wrong-hash test fails against the old installer: with its script download mocked to an empty script, the installer raises but \_download_to was called zero times. The test now requires the pinned URL and both expected and actual hashes.

### 2026-12-17T21:37:53Z quick-ginger-adder

Reviewed: Pinned archive bootstrap meets the criteria; the previous wrong-hash test finding is resolved.
1: pass - make test passes; copied tests to a detached merge-base checkout with an install_verified_archive NotImplementedError stub, and .venv/bin/python -m unittest discover -s tests/unit -p test_bootstrap.py -v reported test_installs_only_matching_hash ERROR.
2: pass - make test passes; the same detached-base test command reported errors for both install subtests and failures for wrong-hash and unpinned-platform tests against the old installer. The wrong-hash test now checks the download and both digests.
3: pass - rg found no astral.sh URL in taidy; README describes both installers; make test, make typecheck and make format passed.

## Summary

Pinned uv bootstrap verifies release archive hashes before extraction. Strengthened wrong-hash coverage requires the download and both checksum values; it fails against the old installer. make format, make test and make typecheck pass.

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
- 2026-12-17T21:26:15Z witty-hazel-newt todo → doing
- 2026-12-17T21:26:22Z witty-hazel-newt: ran work with agent_command
- 2026-12-17T21:26:35Z witty-hazel-newt: wrote the plan
- 2026-12-17T21:27:26Z witty-hazel-newt: changed notes
- 2026-12-17T21:28:26Z witty-hazel-newt: changed summary
- 2026-12-17T21:28:55Z witty-hazel-newt: changed owner
- 2026-12-17T21:28:55Z witty-hazel-newt doing → review
- 2026-12-17T21:31:00Z rosy-khaki-badger: ran review with agent_command
- 2026-12-17T21:32:08Z rosy-khaki-badger: changed acceptance criteria, notes
- 2026-12-17T21:32:08Z rosy-khaki-badger review → doing
- 2026-12-17T21:33:25Z zesty-yellow-crane: ran work with agent_command
- 2026-12-17T21:33:37Z zesty-yellow-crane: wrote the plan
- 2026-12-17T21:34:05Z zesty-yellow-crane: changed notes
- 2026-12-17T21:34:58Z zesty-yellow-crane: changed summary
- 2026-12-17T21:35:40Z zesty-yellow-crane: changed owner
- 2026-12-17T21:35:40Z zesty-yellow-crane doing → review
- 2026-12-17T21:37:08Z quick-ginger-adder: ran review with agent_command
- 2026-12-17T21:37:53Z quick-ginger-adder: changed notes; ticked acceptance criteria
- 2026-12-17T21:37:53Z quick-ginger-adder review → done
