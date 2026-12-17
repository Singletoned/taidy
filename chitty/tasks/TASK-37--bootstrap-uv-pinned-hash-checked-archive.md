---
title: "Bootstrap uv: pinned, hash-checked archive"
status: planning
labels:
  - epic:verified-bootstrap
  - security
  - owner:plan-loop
depends_on:
  - TASK-13
created: 2026-12-05
moved_from: TASK-BSP24N
---

## Description

`bootstrap_uv` in `taidy/cli.py` pipes `https://astral.sh/uv/install.sh` to `sh`: it installs whatever uv is current that day, from a script Taidy never checks. Replace it with a pinned uv release archive from GitHub, checked against a SHA256 stored in Taidy before anything is extracted. A checksum fetched from the same server catches corruption, not tampering, so the hash must live in Taidy. Do not use pip; uv-made virtual environments have none.

### What to build

- New module `taidy/bootstrap.py`. Move `bootstrap`, `bootstrap_uv`, `bootstrap_node`, `_download`, `_find_nvm_node_bin` and `_add_bootstrapped_paths` into it from `taidy/cli.py`, which imports and keeps calling them (`tests/unit/test_linter_execution.py` patches `taidy.cli._add_bootstrapped_paths`, which still works). `bootstrap_node` and the string-returning `_download` it uses stay as they are.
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

  These hashes were checked against the downloaded 0.13.13 archives. The static musl builds run on glibc too. The URL is `https://github.com/astral-sh/uv/releases/download/<UV_VERSION>/<asset>`. The binaries sit in the archive under the asset name without `.tar.gz`.

- Platform key: `(platform.system(), platform.machine())`, normalising `aarch64` to `arm64` and `amd64` to `x86_64`.
- `install_verified_archive(archive: Path, sha256: str, destination: Path) -> None`, stubbed first with `NotImplementedError`. Check the hash before creating anything; on a mismatch raise `RuntimeError` naming both hashes. On a match, extract with `tarfile` into a temporary directory beside `destination` and rename it into place, removing the temporary directory if extraction fails.
- `_download_to(url: str, destination: Path) -> None`: downloads to a file with `curl` or `wget`.
- `bootstrap_uv()`: if `<cache>/uv/<UV_VERSION>/bin/uv` exists, report it and return `False`. Otherwise look up the pin, raising `RuntimeError` naming system and machine when there is none. Download, verify and extract, and put `uv` and `uvx` in `<cache>/uv/<UV_VERSION>/bin/`. `_add_bootstrapped_paths` adds that directory; `<cache>/uv/bin` is no longer read.

Out of scope: Node and nvm; the pin-refresh script; Windows; other platforms; the `README.md` line suggesting users install uv with its own script, which users run themselves.

Property testing: criterion 1, with Hypothesis (already in the dev group).

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/unit/test_bootstrap.py::TestVerifiedArchive::test_installs_only_matching_hash`: for any flat archive (file names from `[a-z]{1,8}`, any bytes) and a pin hash that either matches the archive or differs from it, `install_verified_archive` extracts exactly those files to the destination on a match. On a mismatch it raises `RuntimeError` naming both hashes and creates nothing beside the destination. Fails against the stub.
- [ ] New tests in `tests/unit/test_bootstrap.py::TestBootstrapUv`, each patching `platform.system` and `platform.machine` so they pass on any host and failing before the change. `test_installs_pinned_uv`: with `XDG_CACHE_HOME` set to a temporary directory, `taidy.bootstrap._download_to` patched to copy a locally built `uv-x86_64-unknown-linux-musl.tar.gz` (holding `uv-x86_64-unknown-linux-musl/uv` and `uvx`, mode `0o755`), and `taidy.bootstrap_pins.UV_ARCHIVES` patched to that file's hash, `bootstrap_uv()` leaves `uv` and `uvx` in `<XDG_CACHE_HOME>/taidy/uv/<UV_VERSION>/bin/` passing `os.access(path, os.X_OK)`. `subprocess.run` is never called with `["sh"]`. A second call returns `False` without downloading. `test_unpinned_platform`: `("Linux", "riscv64")` raises `RuntimeError` naming both values.
- [ ] No `install.sh` URL remains in `taidy/`. The `README.md` Bootstrap section says uv comes from a pinned, hash-checked release archive. `make test`, `make typecheck` and `make format` pass.

## Notes

### 2026-12-05T10:52:47Z friendly-yellow-urchin

The acceptance criteria conflict with the stated Node scope: criterion 3 requires no `install.sh` URL anywhere in `taidy/`, but `bootstrap_node` currently downloads `https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh` and the description explicitly says it stays as it is and Node/nvm are out of scope. Please clarify criterion 3 to prohibit the uv installer URL specifically, or change the Node scope. Recommend limiting it to uv so this ticket does not alter Node installation or obscure the existing URL.

### 2026-12-05T10:52:54Z friendly-yellow-urchin

Criterion 3 requires no `install.sh` URL anywhere in `taidy/`, but `bootstrap_node` downloads `https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh` and the description says it stays as it is and Node/nvm are out of scope. Please clarify criterion 3 to prohibit the uv installer URL specifically, or change the Node scope. Recommend limiting it to uv so this ticket does not alter Node installation or obscure the existing URL.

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
