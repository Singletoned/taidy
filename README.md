# taidy

[![CI](https://github.com/singletoned/taidy/actions/workflows/check.yml/badge.svg)](https://github.com/singletoned/taidy/actions/workflows/check.yml)
[![PyPI](https://img.shields.io/pypi/v/taidy)](https://pypi.org/project/taidy/)
[![Python 3.8+](https://img.shields.io/pypi/pyversions/taidy)](https://pypi.org/project/taidy/)

A conservative linter/formatter for AI-agent and developer workflows. Run one command across a mixed-language repo: taidy picks the best installed tool for each file, uses your existing project config, and reports unchecked files cleanly instead of failing on unsupported types or missing tools. Zero runtime dependencies (Python 3.8+ standard library only).

## Install

```bash
uv tool install taidy
```

Or with pip:

```bash
pip install taidy
```

Or run the pre-built Docker image without installing tools locally (see [DOCKER.md](DOCKER.md)):

```bash
docker run --rm -v "$(pwd):/workspace" ghcr.io/singletoned/taidy:latest .
```

## Usage

```bash
taidy .                        # Format and lint the current directory
taidy main.py app.js style.css # Format and lint specific files
taidy lint src/                # Lint only
taidy format src/              # Format only
taidy suggest                  # Show missing tools for this project
taidy security .               # Scan Python files with Bandit
taidy docker .                 # Run via the Docker image
taidy --json .                 # Machine-readable output
```

You can also invoke it as `python -m taidy`. Run `taidy --help` for all flags.

- **Security scans**: `taidy security` runs Bandit (via `PATH` or `uvx`; install with `uv tool install bandit`). It reports findings and unscanned files, and exits `0` whenever the scan itself ran.
- **Runtime bootstrap**: `taidy bootstrap` caches `uv` (from a pinned, hash-checked release) and Node.js (via the unverified `nvm` installer script) only when they are not already on `PATH`.

## Supported Tools

taidy guarantees these tools when installed locally, and in the Docker image where marked:

| Files                     | Linter       | Formatter    | Local | Docker             |
| ------------------------- | ------------ | ------------ | ----- | ------------------ |
| Python                    | Ruff         | Ruff         | Yes   | Yes                |
| JavaScript and TypeScript | ESLint       | Prettier     | Yes   | Yes                |
| JSON, CSS, SCSS, HTML     | Prettier     | Prettier     | Yes   | Yes                |
| Markdown                  | mdformat     | mdformat     | Yes   | Pending            |
| Go                        | gofmt        | gofmt        | Yes   | Yes                |
| Rust                      | rustfmt      | rustfmt      | Yes   | Yes                |
| Ruby                      | RuboCop      | RuboCop      | Yes   | Yes                |
| PHP                       | PHP CS Fixer | PHP CS Fixer | Yes   | Yes                |
| Shell                     | ShellCheck   | shfmt        | Yes   | Yes                |
| YAML                      | yamllint     | Prettier     | Yes   | Yes                |
| TOML                      | Tombi        | Tombi        | Yes   | Yes                |
| GitHub Actions workflows  | actionlint   | Prettier     | Yes   | Not yet guaranteed |

Markdown uses `mdformat` with `mdformat-gfm` and `mdformat-frontmatter` (preserving ordered list numbers), not Prettier. Install with `uv tool install mdformat --with mdformat-gfm --with mdformat-frontmatter` or let taidy fall back to `uvx`.

taidy also keeps best-effort compatibility adapters and fallbacks for other file types, though they are not release guarantees. The canonical policy lives in `ADAPTER_MANIFEST` in [taidy/cli.py](taidy/cli.py).

## How It Works

- **Format, then lint**: Default mode formats first, runs linting, and repeats formatting and linting on changed files until they settle (failing if changes persist after three passes). `taidy lint` runs once.
- **Tool resolution**: Checks `PATH` in priority order and falls back to reviewed transient runners (`uvx` for Ruff, mdformat, and Tombi; `bunx` for Prettier) when needed.
- **Exit codes**: `0` means every selected, available tool succeeded. Unsupported or unavailable files are reported as `not_checked` (with a summary pointing to `taidy suggest`) and do not fail the run. Non-zero means a tool reported findings or failed; `2` means invalid CLI usage. `--json` returns `files_processed`, `tools_used`, `errors`, `not_checked`, and `unavailable`.
- **Ignores and safety**: Directory discovery skips paths matching Git ignore patterns in the Git root's `.taidyignore` (including tracked files; explicit file paths still run). Prettier also applies the project root's `.gitignore` and `.prettierignore`, even for explicit paths. taidy refuses to run on files containing Git conflict markers.

## Development

Requires Python 3.8+, `make`, and `uv` (plus Docker for container tests).

```bash
make test         # Unit and integration tests
make test-docker  # End-to-end tests in containers
make typecheck    # Mypy type checks
make format       # Format the repo with taidy
make check        # Fast tests, lint, and type checks
make dist         # Build distribution packages
```

## License

MIT. See [LICENSE](LICENSE).
