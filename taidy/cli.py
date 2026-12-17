"""Taidy CLI - A conservative linter/formatter for AI-agent and developer workflows."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Tuple

from taidy import __version__ as VERSION
from taidy.bootstrap_pins import UV_ARCHIVES, UV_VERSION

CommandSignature = Tuple[str, Tuple[str, ...]]
MAX_FORMAT_PASSES = 3

# Help text constants
USAGE_TEXT = """
Usage: taidy [flags] [command] <files_or_directories...>

Commands:
  lint       Lint files only (no formatting)
  format     Format files only (no linting)
  security   Scan Python files for security findings
  suggest    Analyze project and suggest tools to install
  bootstrap  Provision uv and Node.js in Taidy's cache when needed
  docker     Run taidy in Docker with all tools pre-installed
  (none)     Both lint and format (default)

Flags:
  -h, --help     Show this help message
  --version      Show version information
  -q, --quiet    Suppress warnings (errors only)
  --verbose      Show verbose output (info level)
  --json         Output results as JSON (for automation)
  --dry-run      Show what would be run without executing

Examples:
  taidy file.py          # Lint and format a single file
  taidy .                # Process current directory
  taidy lint src/        # Lint only
  taidy --json .         # JSON output for automation
  taidy suggest          # Show missing tools

Curated support: Python, JS/TS, Go, Rust, Ruby, PHP, Shell, JSON, CSS, HTML, Markdown, YAML,
TOML, and GitHub Actions.

Exit status: 0 means all available selected tools completed successfully. Files without an
adapter or available tool are reported as not checked and do not make the command fail."""

DIRECTORY_PROCESSING_TEXT = """Directory Processing:
  When a directory is specified, taidy recursively finds all supported files
  and processes them. Common directories like .git/, node_modules/, and
  __pycache__/ are automatically ignored."""

SUPPORTED_LANGUAGES_TEXT = """Supported file types and linters:
  Python:       ruff → black → flake8 → pylint → python -m py_compile → uvx ruff
  JavaScript:   eslint → prettier → node --check
  TypeScript:   eslint → tsc --noEmit → prettier
  Go:           gofmt
  Rust:         rustfmt
  Ruby:         rubocop
  PHP:          php-cs-fixer
  Shell:        shellcheck → beautysh (linting), shfmt → beautysh (formatting)
  JSON/CSS:     prettier
  HTML:         prettier
  Markdown:     mdformat (GFM and frontmatter plugins) → uvx mdformat
  YAML:         yamllint → prettier
  TOML:         tombi lint → tombi format
  GitHub Actions: actionlint → yamllint → prettier (.github/workflows/*.yml)

Curated support is limited to the file types above. Other adapters, including Terraform, Makefile,
Justfile and Pug, are best-effort compatibility features and are not
part of the release guarantee.

Taidy automatically detects available tools and uses the first suitable candidate. A missing adapter
or tool is reported as not checked and does not make the command fail. Exit status 0 guarantees only
that every selected available tool completed successfully."""

# Configure logging
logger = logging.getLogger(__name__)

JUSTFILE_NAMES: set[str] = {"justfile", "justfile.just"}
MAKEFILE_NAMES: set[str] = {"makefile", "gnumakefile"}
JINJA_HTML_SUFFIX = ".jinja.html"

# Extensions that are inherently unlintable/unformattable (binary/opaque assets)
ALWAYS_UNFORMATTABLE_EXTENSIONS: set[str] = {
    "",
    ".txt",
    ".log",
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".class",
    ".o",
    ".obj",
    ".wasm",
    ".zip",
    ".tar",
    ".gz",
    ".tgz",
    ".rar",
    ".7z",
    ".dmg",
    ".iso",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".ico",
    ".bmp",
    ".psd",
    ".ai",
    ".tif",
    ".tiff",
    ".mp3",
    ".wav",
    ".flac",
    ".aac",
    ".m4a",
    ".ogg",
    ".mp4",
    ".mov",
    ".avi",
    ".mkv",
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
    ".eot",
    ".bin",
    ".dat",
    ".img",
}


def setup_logging(verbose: bool = False, quiet: bool = False) -> None:
    """Setup logging to stdout with appropriate format"""
    # Only setup if not already configured
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter("%(levelname)s: %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        # Set log level based on verbosity flags
        if quiet:
            logger.setLevel(logging.ERROR)
        elif verbose:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.WARNING)


class Mode(Enum):
    BOTH = "both"  # Both lint and format
    LINT = "lint"  # Lint only
    FORMAT = "format"  # Format only


@dataclass
class LinterCommand:
    """Represents a linter command that can be tried"""

    available: Callable[[], bool]
    command: Callable[[list[str]], tuple[str, list[str]]]
    supports_directories: bool = False
    runner: str = "PATH"
    # Dynamic adapters can declare a package without executing command builders.
    candidate_tool: str | None = None


@dataclass(frozen=True)
class Adapter:
    """Canonical runtime policy for one file selector."""

    selector: str
    linters: tuple[LinterCommand, ...]
    formatters: tuple[LinterCommand, ...]
    suggestion_tools: tuple[str, ...]
    docker_status: str
    support_level: str
    setup_status: str
    lint_supports_directories: bool
    format_supports_directories: bool
    candidates: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class AdapterManifestEntry:
    """Declarative release policy for one adapter selector."""

    selector: str
    suggestion_tools: tuple[str, ...]
    docker_status: str
    support_level: str


@dataclass
class ProcessingResult:
    """Result of processing files"""

    files_processed: int
    exit_code: int
    tools_used: list[str]
    errors: list[str]
    not_checked: list[str]
    unavailable: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "files_processed": self.files_processed,
            "exit_code": self.exit_code,
            "tools_used": self.tools_used,
            "errors": self.errors,
            "not_checked": self.not_checked,
            "unavailable": self.unavailable,
        }


# Cache for command availability to avoid repeated shutil.which() calls
_command_availability_cache: dict[str, bool] = {}


def is_command_available(cmd: str) -> bool:
    """Check if a command is available in PATH, with caching"""
    if cmd not in _command_availability_cache:
        _command_availability_cache[cmd] = shutil.which(cmd) is not None
    return _command_availability_cache[cmd]


def mdformat_has_plugins(version_output: str) -> bool:
    names = {name.replace("_", "-") for name in re.findall(r"[\w-]+", version_output)}
    return {"mdformat-gfm", "mdformat-frontmatter"} <= names


@lru_cache(maxsize=1)
def _mdformat_on_path_has_plugins() -> bool:
    if not is_command_available("mdformat"):
        return False
    result = subprocess.run(["mdformat", "--version"], check=True, capture_output=True, text=True)
    return mdformat_has_plugins(result.stdout)


def _taidy_cache_dir() -> Path:
    cache_root = os.environ.get("XDG_CACHE_HOME")
    if cache_root:
        return Path(cache_root) / "taidy"
    return Path.home() / ".cache" / "taidy"


def _find_nvm_node_bin() -> Path | None:
    """Find the bin directory of the node version installed by nvm in our cache."""
    nvm_dir = _taidy_cache_dir() / "nvm"
    versions_dir = nvm_dir / "versions" / "node"
    if not versions_dir.exists():
        return None
    # Pick the first (usually only) installed version
    for version_dir in sorted(versions_dir.iterdir(), reverse=True):
        bin_dir = version_dir / "bin"
        if bin_dir.exists() and (bin_dir / "node").exists():
            return bin_dir
    return None


def _add_bootstrapped_paths() -> None:
    """Add bootstrapped tool directories to PATH so is_command_available finds them."""
    path_dirs = []

    # uv bin dir
    uv_bin = _taidy_cache_dir() / "uv" / UV_VERSION / "bin"
    if uv_bin.exists():
        path_dirs.append(str(uv_bin))

    # node bin dir (installed via nvm)
    node_bin = _find_nvm_node_bin()
    if node_bin:
        path_dirs.append(str(node_bin))

    if path_dirs:
        current_path = os.environ.get("PATH", "")
        os.environ["PATH"] = os.pathsep.join(path_dirs) + os.pathsep + current_path


def _download(url: str) -> str:
    """Download a URL and return the content as a string. Uses curl or wget."""
    if shutil.which("curl"):
        result = subprocess.run(
            ["curl", "-fsSL", url], capture_output=True, text=True, timeout=120, check=False
        )
        if result.returncode != 0:
            raise RuntimeError(f"curl failed: {result.stderr}")
        return result.stdout
    elif shutil.which("wget"):
        result = subprocess.run(
            ["wget", "-qO-", url], capture_output=True, text=True, timeout=120, check=False
        )
        if result.returncode != 0:
            raise RuntimeError(f"wget failed: {result.stderr}")
        return result.stdout
    else:
        raise RuntimeError("Neither curl nor wget is available")


def _download_to(url: str, destination: Path) -> None:
    """Download a URL to a file using curl or wget."""
    if shutil.which("curl"):
        command = ["curl", "-fsSL", "-o", str(destination), url]
    elif shutil.which("wget"):
        command = ["wget", "-qO", str(destination), url]
    else:
        raise RuntimeError("Neither curl nor wget is available")
    result = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False)
    if result.returncode:
        raise RuntimeError(f"{command[0]} failed: {result.stderr}")


def install_verified_archive(archive: Path, sha256: str, destination: Path) -> None:
    """Verify an archive before extracting it into its final location."""
    digest = hashlib.sha256()
    with archive.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != sha256:
        raise RuntimeError(f"SHA256 mismatch: expected {sha256}, got {actual}")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        extracted = Path(tmp) / "extracted"
        extracted.mkdir()
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(extracted)
        extracted.rename(destination)


def bootstrap_uv() -> bool:
    """Install pinned uv to the taidy cache directory. Returns True if installed."""
    install_dir = _taidy_cache_dir() / "uv" / UV_VERSION
    uv_bin = install_dir / "bin" / "uv"
    if uv_bin.exists():
        print(f"  uv: already installed at {uv_bin}")
        return False

    system, machine = platform.system(), platform.machine()
    machine = {"aarch64": "arm64", "amd64": "x86_64"}.get(machine, machine)
    if (system, machine) not in UV_ARCHIVES:
        raise RuntimeError(f"No pinned uv archive for {system} {machine}")
    asset, sha256 = UV_ARCHIVES[system, machine]
    print("  uv: installing...")
    install_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=install_dir.parent) as tmp:
        root = Path(tmp)
        archive = root / asset
        _download_to(
            f"https://github.com/astral-sh/uv/releases/download/{UV_VERSION}/{asset}", archive
        )
        extracted = root / "extracted"
        install_verified_archive(archive, sha256, extracted)
        staging = root / "install"
        staging.mkdir()
        (extracted / asset[:-7]).rename(staging / "bin")
        staging.rename(install_dir)
    print(f"  uv: installed to {uv_bin}")
    return True


def bootstrap_node() -> bool:
    """Install nvm and node to the taidy cache directory. Returns True if installed."""
    nvm_dir = _taidy_cache_dir() / "nvm"
    nvm_sh = nvm_dir / "nvm.sh"

    # Check if node is already available via our nvm install
    node_bin = _find_nvm_node_bin()
    if node_bin and (node_bin / "node").exists():
        print(f"  node: already installed at {node_bin / 'node'}")
        return False

    print("  nvm: installing...")
    nvm_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["NVM_DIR"] = str(nvm_dir)
    env["PROFILE"] = "/dev/null"  # Don't modify shell profiles

    script = _download("https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh")
    result = subprocess.run(
        ["sh"], input=script, capture_output=True, text=True, env=env, timeout=120, check=False
    )
    if result.returncode != 0:
        raise RuntimeError(f"nvm installer failed: {result.stderr}")

    if not nvm_sh.exists():
        raise RuntimeError(f"nvm installer completed but {nvm_sh} not found")

    print("  nvm: installed")

    # Now install the latest LTS node using nvm
    print("  node: installing LTS version...")
    install_cmd = f'source "{nvm_sh}" && nvm install --lts'
    result = subprocess.run(
        ["bash", "-c", install_cmd],
        capture_output=True,
        text=True,
        env=env,
        timeout=300,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"node installation failed: {result.stderr}")

    node_bin = _find_nvm_node_bin()
    if not node_bin:
        raise RuntimeError("node installation completed but node binary not found")

    print(f"  node: installed to {node_bin / 'node'}")
    return True


def bootstrap() -> int:
    """Install missing tools (uv, node) to the taidy cache directory."""
    cache_dir = _taidy_cache_dir()
    print(f"Taidy bootstrap (cache: {cache_dir})")
    print()

    installed = []
    skipped = []

    # Check what's already available system-wide
    checks = [
        ("uv", ["uv", "uvx"], bootstrap_uv),
        ("node", ["node", "npm", "npx"], bootstrap_node),
    ]

    for name, commands, installer in checks:
        # If all commands are already on PATH, skip
        all_available = all(shutil.which(cmd) is not None for cmd in commands)
        if all_available:
            print(f"  {name}: already available on system PATH")
            skipped.append(name)
            continue

        try:
            did_install = installer()
            if did_install:
                installed.append(name)
            else:
                skipped.append(name)
        except RuntimeError as e:
            print(f"  {name}: FAILED - {e}", file=sys.stderr)
            return 1

    # Update PATH so subsequent commands find the new tools
    _add_bootstrapped_paths()

    print()
    if installed:
        print(f"Installed: {', '.join(installed)}")
    if skipped:
        print(f"Already available: {', '.join(skipped)}")
    if not installed:
        print("Nothing to install.")

    return 0


def _ensure_prettier_pug_install() -> tuple[Path, Path]:
    cache_dir = _taidy_cache_dir() / "prettier-pug"
    prettier_bin = cache_dir / "node_modules" / "prettier" / "bin" / "prettier.cjs"
    plugin_file = cache_dir / "node_modules" / "@prettier" / "plugin-pug" / "dist" / "index.js"
    if not (prettier_bin.exists() and plugin_file.exists()):
        cache_dir.mkdir(parents=True, exist_ok=True)
        if not is_command_available("npm"):
            raise RuntimeError("npm is required to install prettier and @prettier/plugin-pug")
        subprocess.run(
            [
                "npm",
                "install",
                "--no-save",
                "--prefix",
                str(cache_dir),
                "prettier",
                "@prettier/plugin-pug",
            ],
            check=True,
        )
    return prettier_bin, plugin_file


def _pug_prettier_command(files: list[str]) -> tuple[str, list[str]]:
    prettier_bin, plugin_file = _ensure_prettier_pug_install()
    return (
        "node",
        [
            str(prettier_bin),
            "--write",
            "--log-level",
            "error",
            "--plugin",
            str(plugin_file),
        ]
        + prettier_editorconfig_args(find_git_root(Path.cwd()))
        + files,
    )


def detect_linux_distribution() -> dict[str, str] | None:
    """Detect Linux distribution using /etc/os-release file"""
    try:
        os_release_path = Path("/etc/os-release")
        if not os_release_path.exists():
            return None

        with open(os_release_path, "r") as f:
            content = f.read()

        # Parse os-release file
        info = {}
        for line in content.splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                # Remove quotes from value
                value = value.strip('"').strip("'")
                info[key] = value

        # Map common distribution identifiers
        distribution_map = {
            "ubuntu": "ubuntu",
            "debian": "debian",
            "fedora": "fedora",
            "rhel": "rhel",
            "centos": "centos",
            "arch": "arch",
            "manjaro": "arch",  # Manjaro is Arch-based
            "opensuse": "opensuse",
            "suse": "opensuse",
            "alpine": "alpine",
        }

        # Try to identify distribution
        distribution = None
        if "ID" in info:
            distribution = distribution_map.get(info["ID"].lower())

        if not distribution and "ID_LIKE" in info:
            # Check ID_LIKE for derivative distributions
            for id_like in info["ID_LIKE"].split():
                distribution = distribution_map.get(id_like.lower())
                if distribution:
                    break

        if not distribution:
            distribution = "generic"

        return {
            "distribution": distribution,
            "version": info.get("VERSION_ID", ""),
            "name": info.get("NAME", ""),
            "pretty_name": info.get("PRETTY_NAME", ""),
        }
    except OSError:
        return None


def get_platform_info() -> dict[str, Any]:
    """Get platform information including OS type and Linux distribution details"""
    system = platform.system().lower()

    info = {
        "system": system,
        "distribution": None,
        "version": "",
        "name": "",
        "pretty_name": "",
    }

    if system == "linux":
        linux_info = detect_linux_distribution()
        if linux_info:
            info.update(linux_info)
    elif system == "darwin":
        info["pretty_name"] = "macOS"
    elif system == "windows":
        info["pretty_name"] = "Windows"

    return info


def is_git_repository(directory: Path) -> bool:
    """Check if a directory is inside a git repository"""
    return find_git_root(directory) is not None


def find_git_root(directory: Path) -> Path | None:
    """Find the root of the git repository containing the directory"""
    current = directory.resolve()
    while current != current.parent:
        if (current / ".git").exists():
            return current
        current = current.parent
    return None


def get_git_ignored_files(git_root: Path) -> frozenset[str]:
    """Get ignored paths relative to the Git root."""
    command = ["git", "status", "--ignored", "--porcelain=v1", "-z", "--untracked-files=normal"]
    try:
        result = subprocess.run(
            command, cwd=git_root, capture_output=True, text=True, timeout=10, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"{' '.join(command)} failed: {error}") from error
    if result.returncode:
        raise RuntimeError(
            f"{' '.join(command)} failed with exit code {result.returncode}: {result.stderr}"
        )
    return frozenset(entry[3:] for entry in result.stdout.split("\0") if entry.startswith("!! "))


def get_taidy_ignored_files(git_root: Path, paths: list[str]) -> frozenset[str]:
    """Match paths using Git in an empty worktree, isolated from other ignore files."""
    ignore_file = git_root / ".taidyignore"
    if not ignore_file.exists():
        return frozenset()
    with tempfile.TemporaryDirectory() as directory:
        commands = [
            ["git", "-c", "init.templateDir=", "init", "-q", directory],
            [
                "git",
                "-c",
                f"core.excludesFile={ignore_file}",
                "check-ignore",
                "--no-index",
                "-z",
                "--stdin",
            ],
        ]
        for command in commands:
            try:
                result = subprocess.run(
                    command,
                    cwd=directory,
                    input="".join(path + "\0" for path in paths) if "--stdin" in command else None,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as error:
                raise RuntimeError(f"{' '.join(command)} failed: {error}") from error
            if result.returncode not in ((0, 1) if "--stdin" in command else (0,)):
                raise RuntimeError(
                    f"{' '.join(command)} failed with exit code {result.returncode}: "
                    f"{result.stderr}"
                )
    return frozenset(result.stdout.split("\0")) - {""}


def is_git_ignored(relative_path: str, ignored_entries: frozenset[str]) -> bool:
    """Match ignored files and directories at component boundaries."""
    return relative_path in ignored_entries or any(
        entry.endswith("/") and relative_path.startswith(entry) for entry in ignored_entries
    )


def _get_logger_level() -> int:
    """Return a usable numeric log level even when logger is patched."""
    level: Any = logger.getEffectiveLevel()
    if isinstance(level, int):
        return level
    return logging.WARNING


def discover_files_in_directory(directory_path: str) -> list[str]:
    """Discover all supported files in a directory recursively"""
    supported_extensions = set(ADAPTER_CATALOGUE)

    # Common directories to ignore (defaults)
    default_ignore_directories = {
        ".git",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        "dist",
        "build",
        ".venv",
        "venv",
        ".env",
        "env",
        "*.egg-info",
        ".mypy_cache",
        ".ruff_cache",
        ".coverage",
    }

    discovered_files = []
    directory = Path(directory_path)

    # Check if directory is in a git repository and get ignored files
    git_root = find_git_root(directory)
    paths = list(directory.rglob("*"))
    git_ignored_files = (
        get_git_ignored_files(git_root)
        | get_taidy_ignored_files(
            git_root,
            [
                path.resolve().relative_to(git_root).as_posix()
                for path in paths
                if path.is_file() and not path.is_symlink()
            ],
        )
        if git_root
        else frozenset()
    )

    for file_path in paths:
        # Do not follow links: a target can be outside the requested directory,
        # and directory links can introduce cycles or duplicate files.
        if file_path.is_symlink():
            logger.debug(f"Skipping symbolic link during discovery: {file_path}")
            continue

        # Skip if it's not a file
        if not file_path.is_file():
            continue

        # Skip heavyweight project directories during Taidy's own discovery pass.
        if any(part in default_ignore_directories for part in file_path.parts):
            continue

        # Skip if file should be ignored by git (only if we're in a git repo)
        if git_root and is_git_ignored(
            file_path.resolve().relative_to(git_root).as_posix(), git_ignored_files
        ):
            continue

        # Check if extension is supported
        ext = file_path.suffix.lower()
        is_supported = ext in supported_extensions

        # Special case: Justfile files
        if not is_supported and file_path.name.lower() in JUSTFILE_NAMES:
            is_supported = True

        # Special case: Makefile files
        if not is_supported and file_path.name.lower() in MAKEFILE_NAMES:
            is_supported = True

        # Special case: GitHub Actions workflow files
        if (
            not is_supported
            and file_path.suffix.lower() in [".yml", ".yaml"]
            and ".github/workflows" in str(file_path)
        ):
            is_supported = True

        if not is_supported:
            continue

        discovered_files.append(str(file_path))

    return sorted(discovered_files)


def prettier_ignore_args(root: Path) -> list[str]:
    return [
        "--ignore-path",
        str(root / ".gitignore"),
        "--ignore-path",
        str(root / ".prettierignore"),
    ]


def prettier_editorconfig_args(root: Path | None) -> list[str]:
    if root is not None and (root / ".git").is_file() and not (root / ".editorconfig").exists():
        return ["--no-editorconfig"]
    return []


def _prettier_ignore_args() -> list[str]:
    cwd = Path.cwd()
    root = find_git_root(cwd)
    return prettier_editorconfig_args(root) + prettier_ignore_args(root or cwd)


# Shared command lists to reduce duplication in LINTER_MAP/FORMATTER_MAP
def _mdformat_candidates(check: bool) -> list[LinterCommand]:
    args = (["--check"] if check else []) + ["--number"]
    return [
        LinterCommand(
            available=lambda: _mdformat_on_path_has_plugins(),
            command=lambda files: ("mdformat", args + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("uvx"),
            command=lambda files: (
                "uvx",
                ["--with", "mdformat-gfm", "--with", "mdformat-frontmatter", "mdformat"]
                + args
                + files,
            ),
            runner="uvx",
            candidate_tool="mdformat",
        ),
    ]


_prettier_check = [
    LinterCommand(
        available=lambda: is_command_available("prettier"),
        command=lambda files: (
            "prettier",
            ["--check", "--log-level", "warn"] + _prettier_ignore_args() + files,
        ),
    ),
    LinterCommand(
        available=lambda: is_command_available("bunx"),
        command=lambda files: (
            "bunx",
            ["prettier", "--check", "--log-level", "warn"] + _prettier_ignore_args() + files,
        ),
        runner="bunx",
    ),
]

_prettier_write = [
    LinterCommand(
        available=lambda: is_command_available("prettier"),
        command=lambda files: (
            "prettier",
            ["--write", "--log-level", "error"] + _prettier_ignore_args() + files,
        ),
        supports_directories=True,
    ),
    LinterCommand(
        available=lambda: is_command_available("bunx"),
        command=lambda files: (
            "bunx",
            ["prettier", "--write", "--log-level", "error"] + _prettier_ignore_args() + files,
        ),
        supports_directories=True,
        runner="bunx",
    ),
]

_shell_lint = [
    LinterCommand(
        available=lambda: is_command_available("shellcheck"),
        command=lambda files: ("shellcheck", ["-S", "warning"] + files),
    ),
    LinterCommand(
        available=lambda: is_command_available("beautysh"),
        command=lambda files: ("beautysh", ["--check"] + files),
    ),
]

_shell_format = [
    LinterCommand(
        available=lambda: is_command_available("shfmt"),
        command=lambda files: ("shfmt", ["-w"] + files),
    ),
    LinterCommand(
        available=lambda: is_command_available("beautysh"),
        command=lambda files: ("beautysh", files),
    ),
]

_terraform_lint = [
    LinterCommand(
        available=lambda: is_command_available("terraform"),
        command=lambda files: ("terraform", ["validate"] + files),
    ),
    LinterCommand(
        available=lambda: is_command_available("tflint"),
        command=lambda files: ("tflint", ["--quiet"] + files),
    ),
]

_terraform_format = [
    LinterCommand(
        available=lambda: is_command_available("terraform"),
        command=lambda files: ("terraform", ["fmt"] + files),
    ),
]

_yaml_lint = [
    LinterCommand(
        available=lambda: is_command_available("yamllint"),
        command=lambda files: ("yamllint", ["--quiet"] + files),
    ),
    LinterCommand(
        available=lambda: is_command_available("prettier"),
        command=lambda files: (
            "prettier",
            ["--check", "--log-level", "warn"] + _prettier_ignore_args() + files,
        ),
    ),
]

# LinterConfig maps file extensions to sequences of linter commands to try in order
LINTER_MAP: dict[str, list[LinterCommand]] = {
    ".py": [
        LinterCommand(
            available=lambda: is_command_available("ruff"),
            command=lambda files: ("ruff", ["check", "--quiet"] + files),
            supports_directories=True,
        ),
        LinterCommand(
            available=lambda: is_command_available("black"),
            command=lambda files: ("black", ["--check", "--quiet"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("flake8"),
            command=lambda files: ("flake8", ["--quiet"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("pylint"),
            command=lambda files: ("pylint", ["--quiet"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("python"),
            command=lambda files: ("python", ["-m", "py_compile"] + files),
        ),
        # Prefer every installed PATH tool over the transient uvx runner.
        LinterCommand(
            available=lambda: is_command_available("uvx"),
            command=lambda files: ("uvx", ["ruff", "check", "--quiet"] + files),
            supports_directories=True,
            runner="uvx",
        ),
    ],
    ".js": [
        LinterCommand(
            available=lambda: is_command_available("eslint"),
            command=lambda files: ("eslint", ["--quiet"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("prettier"),
            command=lambda files: (
                "prettier",
                ["--check", "--log-level", "warn"] + _prettier_ignore_args() + files,
            ),
        ),
        LinterCommand(
            available=lambda: is_command_available("node"),
            command=lambda files: ("node", ["--check"] + files),
        ),
    ],
    ".jsx": [
        LinterCommand(
            available=lambda: is_command_available("eslint"),
            command=lambda files: ("eslint", ["--quiet"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("prettier"),
            command=lambda files: (
                "prettier",
                ["--check", "--log-level", "warn"] + _prettier_ignore_args() + files,
            ),
        ),
    ],
    ".ts": [
        LinterCommand(
            available=lambda: is_command_available("eslint"),
            command=lambda files: ("eslint", ["--quiet"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("tsc"),
            command=lambda files: ("tsc", ["--noEmit"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("prettier"),
            command=lambda files: (
                "prettier",
                ["--check", "--log-level", "warn"] + _prettier_ignore_args() + files,
            ),
        ),
    ],
    ".tsx": [
        LinterCommand(
            available=lambda: is_command_available("eslint"),
            command=lambda files: ("eslint", ["--quiet"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("tsc"),
            command=lambda files: ("tsc", ["--noEmit"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("prettier"),
            command=lambda files: (
                "prettier",
                ["--check", "--log-level", "warn"] + _prettier_ignore_args() + files,
            ),
        ),
    ],
    ".json": _prettier_check,
    ".css": _prettier_check,
    ".scss": _prettier_check,
    ".html": _prettier_check,
    ".md": _mdformat_candidates(check=True),
    ".go": [
        LinterCommand(
            available=lambda: is_command_available("gofmt"),
            command=lambda files: ("gofmt", ["-l"] + files),
        ),
    ],
    ".rs": [
        LinterCommand(
            available=lambda: is_command_available("rustfmt"),
            command=lambda files: ("rustfmt", ["--check", "--quiet"] + files),
        ),
    ],
    ".rb": [
        LinterCommand(
            available=lambda: is_command_available("rubocop"),
            command=lambda files: ("rubocop", ["--quiet"] + files),
        ),
    ],
    ".php": [
        LinterCommand(
            available=lambda: is_command_available("php-cs-fixer"),
            command=lambda files: (
                "php-cs-fixer",
                ["fix", "--dry-run", "--quiet"] + files,
            ),
        ),
    ],
    ".sh": _shell_lint,
    ".bash": _shell_lint,
    ".zsh": _shell_lint,
    ".yaml": _yaml_lint,
    ".yml": _yaml_lint,
    ".toml": [
        LinterCommand(
            available=lambda: is_command_available("tombi"),
            command=lambda files: ("tombi", ["lint"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("uvx"),
            command=lambda files: ("uvx", ["tombi", "lint"] + files),
            runner="uvx",
        ),
    ],
    ".tf": _terraform_lint,
    ".tfvars": _terraform_lint,
    ".github-workflow": [
        LinterCommand(
            available=lambda: is_command_available("actionlint"),
            command=lambda files: ("actionlint", files),
        ),
        LinterCommand(
            available=lambda: is_command_available("yamllint"),
            command=lambda files: ("yamllint", ["--quiet"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("prettier"),
            command=lambda files: (
                "prettier",
                ["--check", "--log-level", "warn"] + _prettier_ignore_args() + files,
            ),
        ),
    ],
}

# FormatterConfig maps file extensions to sequences of formatter commands to try in order
FORMATTER_MAP: dict[str, list[LinterCommand]] = {
    ".py": [
        LinterCommand(
            available=lambda: is_command_available("ruff"),
            command=lambda files: ("ruff", ["format", "--quiet"] + files),
            supports_directories=True,
        ),
        LinterCommand(
            available=lambda: is_command_available("black"),
            command=lambda files: ("black", ["--quiet"] + files),
            supports_directories=True,
        ),
        # Prefer every installed PATH tool over the transient uvx runner.
        LinterCommand(
            available=lambda: is_command_available("uvx"),
            command=lambda files: ("uvx", ["ruff", "format", "--quiet"] + files),
            supports_directories=True,
            runner="uvx",
        ),
    ],
    ".js": _prettier_write,
    ".jsx": _prettier_write,
    ".ts": _prettier_write,
    ".tsx": _prettier_write,
    ".json": _prettier_write,
    ".css": _prettier_write,
    ".scss": _prettier_write,
    ".html": _prettier_write,
    ".md": _mdformat_candidates(check=False),
    ".pug": [
        LinterCommand(
            available=lambda: is_command_available("node") and is_command_available("npm"),
            command=_pug_prettier_command,
            supports_directories=True,
            candidate_tool="prettier",
        ),
    ],
    ".go": [
        LinterCommand(
            available=lambda: is_command_available("gofmt"),
            command=lambda files: ("gofmt", ["-w"] + files),
            supports_directories=True,
        ),
    ],
    ".rs": [
        LinterCommand(
            available=lambda: is_command_available("rustfmt"),
            command=lambda files: ("rustfmt", ["--quiet"] + files),
            supports_directories=True,
        ),
    ],
    ".rb": [
        LinterCommand(
            available=lambda: is_command_available("rubocop"),
            command=lambda files: ("rubocop", ["-a", "--quiet"] + files),
            supports_directories=True,
        ),
    ],
    ".php": [
        LinterCommand(
            available=lambda: is_command_available("php-cs-fixer"),
            command=lambda files: ("php-cs-fixer", ["fix", "--quiet"] + files),
        ),
    ],
    ".sh": _shell_format,
    ".bash": _shell_format,
    ".zsh": _shell_format,
    ".yaml": _prettier_write,
    ".yml": _prettier_write,
    ".toml": [
        LinterCommand(
            available=lambda: is_command_available("tombi"),
            command=lambda files: ("tombi", ["format"] + files),
        ),
        LinterCommand(
            available=lambda: is_command_available("uvx"),
            command=lambda files: ("uvx", ["tombi", "format"] + files),
            runner="uvx",
        ),
    ],
    ".tf": _terraform_format,
    ".tfvars": _terraform_format,
    ".github-workflow": _prettier_write,
    "makefile": [
        LinterCommand(
            available=lambda: is_command_available("mbake"),
            command=lambda files: ("mbake", ["format"] + files),
        ),
    ],
    "justfile": [
        LinterCommand(
            available=lambda: is_command_available("just"),
            command=lambda files: ("just", ["--fmt", "--unstable"]),
        ),
    ],
}


# This manifest is the single declarative source for release support, Docker
# availability, and installation suggestions. Command construction remains next
# to the command implementations above; `_build_adapter_catalogue()` validates
# that no command adapter exists outside this manifest.
_ADAPTER_MANIFEST_ENTRIES = (
    (".py", ("ruff", "black"), "supported", "curated"),
    (".js", ("eslint", "prettier"), "supported", "curated"),
    (".jsx", ("eslint", "prettier"), "supported", "curated"),
    (".ts", ("eslint", "tsc", "prettier"), "supported", "curated"),
    (".tsx", ("eslint", "tsc", "prettier"), "supported", "curated"),
    (".json", ("prettier",), "supported", "curated"),
    (".css", ("prettier",), "supported", "curated"),
    (".scss", ("prettier",), "supported", "curated"),
    (".html", ("prettier",), "supported", "curated"),
    (".md", ("mdformat",), "supported", "curated"),
    (".go", ("gofmt",), "supported", "curated"),
    (".rs", ("rustfmt",), "supported", "curated"),
    (".rb", ("rubocop",), "supported", "curated"),
    (".php", ("php-cs-fixer",), "supported", "curated"),
    (".sh", ("shellcheck", "shfmt"), "supported", "curated"),
    (".bash", ("shellcheck", "shfmt"), "supported", "curated"),
    (".zsh", ("shellcheck", "shfmt"), "supported", "curated"),
    (".yaml", ("yamllint", "prettier"), "supported", "curated"),
    (".yml", ("yamllint", "prettier"), "supported", "curated"),
    (".toml", ("tombi",), "supported", "curated"),
    (".github-workflow", ("actionlint", "yamllint", "prettier"), "conditional", "curated"),
    (".pug", (), "unavailable", "compatibility"),
    (".tf", ("terraform", "tflint"), "supported", "compatibility"),
    (".tfvars", ("terraform", "tflint"), "supported", "compatibility"),
    ("makefile", ("mbake",), "unavailable", "compatibility"),
    ("justfile", ("just",), "supported", "compatibility"),
)
ADAPTER_MANIFEST = {
    selector: AdapterManifestEntry(selector, suggestion_tools, docker_status, support_level)
    for selector, suggestion_tools, docker_status, support_level in _ADAPTER_MANIFEST_ENTRIES
}


def _candidate_declarations(
    commands: tuple[LinterCommand, ...],
) -> tuple[tuple[str, str], ...]:
    """Declare each package candidate with its PATH or transient runner."""
    candidates = []
    for command in commands:
        if command.candidate_tool:
            package = command.candidate_tool
        else:
            executable, args = command.command([])
            package = executable if command.runner == "PATH" else args[0]
        candidate = (package, command.runner)
        if candidate not in candidates:
            candidates.append(candidate)
    return tuple(candidates)


def _build_adapter_catalogue() -> dict[str, Adapter]:
    """Build runtime adapters and reject command definitions absent from the manifest."""
    configured_selectors = set(LINTER_MAP) | set(FORMATTER_MAP)
    manifest_selectors = set(ADAPTER_MANIFEST)
    if configured_selectors != manifest_selectors:
        raise RuntimeError(
            "Adapter manifest selectors do not match command definitions: "
            f"missing={sorted(configured_selectors - manifest_selectors)}, "
            f"stale={sorted(manifest_selectors - configured_selectors)}"
        )

    catalogue = {}
    for selector, manifest in ADAPTER_MANIFEST.items():
        linters = tuple(LINTER_MAP.get(selector, []))
        formatters = tuple(FORMATTER_MAP.get(selector, []))
        catalogue[selector] = Adapter(
            selector,
            linters,
            formatters,
            manifest.suggestion_tools,
            manifest.docker_status,
            manifest.support_level,
            "suggestion-only" if manifest.suggestion_tools else "not-suggested",
            any(command.supports_directories for command in linters),
            any(command.supports_directories for command in formatters),
            _candidate_declarations(linters + formatters),
        )
    return catalogue


ADAPTER_CATALOGUE = _build_adapter_catalogue()
LINTER_MAP = {
    selector: list(adapter.linters)
    for selector, adapter in ADAPTER_CATALOGUE.items()
    if adapter.linters
}
FORMATTER_MAP = {
    selector: list(adapter.formatters)
    for selector, adapter in ADAPTER_CATALOGUE.items()
    if adapter.formatters
}


def show_usage() -> None:
    """Show usage information"""
    print(USAGE_TEXT, file=sys.stderr)


def show_help() -> None:
    """Show detailed help information"""
    print("Taidy - A conservative linter/formatter for AI-agent and developer workflows\n")
    show_usage()
    print(f"\n{DIRECTORY_PROCESSING_TEXT}")
    print(f"\n{SUPPORTED_LANGUAGES_TEXT}")


def show_version() -> None:
    """Show version information"""
    print(f"Taidy {VERSION}")


# Known versions whose behavior can damage or unexpectedly alter files.
KNOWN_BAD_TOOL_VERSIONS = {"mbake": ((1, 5, 0), "strips the final newline from Makefiles")}
TOOL_VERSION_PATTERN = re.compile(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?")


def tool_version_warning(tool: str, output: str) -> str | None:
    if tool not in KNOWN_BAD_TOOL_VERSIONS:
        return None
    first_good, reason = KNOWN_BAD_TOOL_VERSIONS[tool]
    match = TOOL_VERSION_PATTERN.search(output)
    if not match:
        return f"could not check {tool} version"
    installed = match.group()
    parts = tuple(int(part) for part in installed.split("."))
    version = (parts + (0, 0, 0))[:3]
    if version < first_good:
        good = ".".join(str(part) for part in first_good)
        return f"{tool} {installed} {reason}; upgrade to {good} or later"
    return None


def check_tool_versions(batches: dict[CommandSignature, list[str]], checked: set[str]) -> None:
    for tool, _ in batches:
        if tool not in KNOWN_BAD_TOOL_VERSIONS or tool in checked:
            continue
        checked.add(tool)
        warning: str | None
        try:
            result = subprocess.run(
                [tool, "--version"], capture_output=True, text=True, timeout=120, check=True
            )
        except (OSError, subprocess.SubprocessError):
            warning = f"could not check {tool} version"
        else:
            warning = tool_version_warning(tool, result.stdout + "\n" + result.stderr)
        if warning:
            logger.warning(warning)


# Thread-safe output lock
output_lock = threading.Lock()


def execute_batched_command(cmd_signature: CommandSignature, file_list: list[str]) -> int:
    """Execute a batched command with deduplicated file list"""
    cmd, base_args = cmd_signature

    # Remove duplicates from file list while preserving order
    unique_files = []
    seen = set()
    for file in file_list:
        if file not in seen:
            seen.add(file)
            unique_files.append(file)

    # Special handling for commands that don't take file arguments
    if cmd == "just" and "--fmt" in base_args:
        # just --fmt operates on the justfile in the current directory
        args = list(base_args)
    else:
        # Build final command with files
        args = list(base_args) + unique_files

    with output_lock:
        logger.info(f"Running: {cmd} {' '.join(args)}")

    try:
        result = subprocess.run(
            [cmd] + args, capture_output=True, text=True, env=os.environ, check=False
        )

        stdout = result.stdout
        stderr = result.stderr

        # Print output atomically to avoid mixing
        with output_lock:
            if stdout:
                print(stdout, end="", flush=True)
            if stderr:
                print(stderr, end="", file=sys.stderr, flush=True)

        return result.returncode
    except FileNotFoundError:
        with output_lock:
            logger.error(f"Error executing {cmd}: command not found")
        return 127  # Standard exit code for command not found
    except (OSError, subprocess.SubprocessError) as error:
        with output_lock:
            logger.error(f"Error executing {cmd}: {error}")
        return 1  # General error


def _add_command_batch(
    command_batches: dict[CommandSignature, list[str]],
    linter_cmd: LinterCommand,
    file_list: list[str],
) -> None:
    """Batch only the files Taidy discovered for this adapter.

    Passing a source directory directly lets formatter traversal escape Taidy's
    supported-file and ignore policy, including into untracked binary files.
    """
    cmd, args = linter_cmd.command(file_list)
    base_args = [arg for arg in args if arg not in file_list]
    cmd_signature = (cmd, tuple(base_args))

    if cmd_signature not in command_batches:
        command_batches[cmd_signature] = []
    command_batches[cmd_signature].extend(file_list)


def _render_command(cmd_signature: CommandSignature, file_list: list[str]) -> str:
    cmd, base_args = cmd_signature
    unique_files = list(dict.fromkeys(file_list))
    if cmd == "just" and "--fmt" in base_args:
        args = list(base_args)
    else:
        args = list(base_args) + unique_files
    return f"{cmd} {' '.join(args)}"


def _execute_command_phase(
    command_batches: dict[CommandSignature, list[str]],
    phase_name: str,
) -> tuple[int, list[str], set[str]]:
    if not command_batches:
        return 0, [], set()

    errors = []
    exit_code = 0
    vanished: set[str] = set()

    logger.info(f"Starting {phase_name} phase")
    with ThreadPoolExecutor(max_workers=min(len(command_batches), os.cpu_count() or 1)) as executor:
        future_to_cmd = {
            executor.submit(
                execute_batched_command,
                cmd_signature,
                file_list,
            ): cmd_signature
            for cmd_signature, file_list in command_batches.items()
        }

        failed_batches = []
        for future in as_completed(future_to_cmd):
            cmd_signature = future_to_cmd[future]
            try:
                result = future.result()
                if result != 0:
                    failed_batches.append(cmd_signature)
            except (OSError, subprocess.SubprocessError) as error:
                with output_lock:
                    logger.error(f"Error executing {cmd_signature[0]}: {error}")
                failed_batches.append(cmd_signature)

    for cmd_signature in failed_batches:
        files = command_batches[cmd_signature]
        survivors = [file for file in files if os.path.exists(file)]
        vanished.update(set(files) - set(survivors))
        if not survivors:
            continue
        rendered_command = _render_command(cmd_signature, survivors)
        logger.info(f"Rerunning failed {phase_name} command: {rendered_command}")
        result = execute_batched_command(cmd_signature, survivors)
        if result != 0:
            exit_code = result
            errors.append(f"{cmd_signature[0]} failed with exit code {result}")

    return exit_code, errors, vanished


def compare_snapshots(
    before: dict[str, bytes | None], after: dict[str, bytes | None]
) -> tuple[set[str], set[str]]:
    vanished = {file for file, contents in after.items() if contents is None}
    changed = {
        file
        for file, contents in after.items()
        if contents is not None and contents != before[file]
    }
    return changed, vanished


def _snapshot_file_contents(
    command_batches: dict[CommandSignature, list[str]],
) -> dict[str, bytes | None]:
    contents: dict[str, bytes | None] = {}
    for file_list in command_batches.values():
        for file in file_list:
            try:
                contents[file] = Path(file).read_bytes()
            except FileNotFoundError:
                contents[file] = None
    return contents


def _changed_format_batches(
    command_batches: dict[CommandSignature, list[str]], before_contents: dict[str, bytes | None]
) -> tuple[dict[CommandSignature, list[str]], set[str]]:
    changed, vanished = compare_snapshots(before_contents, _snapshot_file_contents(command_batches))
    return (
        {
            signature: [file for file in files if file in changed]
            for signature, files in command_batches.items()
            if any(file in changed for file in files)
        },
        vanished,
    )


def _execute_format_phase(
    command_batches: dict[CommandSignature, list[str]],
) -> tuple[int, list[str], set[str]]:
    current_batches = command_batches
    vanished: set[str] = set()
    for pass_number in range(1, MAX_FORMAT_PASSES + 1):
        before_contents = _snapshot_file_contents(current_batches)
        exit_code, errors, dropped = _execute_command_phase(current_batches, "format")
        vanished.update(dropped)
        current_batches, missing = _changed_format_batches(current_batches, before_contents)
        vanished.update(missing)
        if exit_code != 0:
            return exit_code, errors, vanished
        if not current_batches:
            return 0, [], vanished
        if pass_number == MAX_FORMAT_PASSES:
            unstable_files = sorted(file for files in current_batches.values() for file in files)
            error = (
                f"Formatters did not stabilise after {MAX_FORMAT_PASSES} passes: "
                f"{', '.join(unstable_files)}"
            )
            logger.error(error)
            return 1, [error], vanished
    raise AssertionError("format stabilization loop exceeded its pass bound")


CONFLICT_MARKERS = (b"<" * 7, b"|" * 7, b">" * 7)


def find_conflict_marker_lines(content: bytes) -> list[int]:
    result = []
    for number, line in enumerate(content.split(b"\n"), 1):
        if line.endswith(b"\r"):
            line = line[:-1]
        if any(line == marker or line.startswith(marker + b" ") for marker in CONFLICT_MARKERS):
            result.append(number)
    return result


FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
BACKTICK_RUN = re.compile(r"`+")


def find_padded_code_spans(text: str) -> list[int]:
    result: list[int] = []
    fence = ""
    for number, line in enumerate(text.split("\n"), 1):
        match = FENCE_OPEN.match(line)
        if fence:
            if (
                match
                and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= len(fence)
                and not match.group(2).strip()
            ):
                fence = ""
            continue
        if match and (match.group(1)[0] == "~" or "`" not in match.group(2)):
            fence = match.group(1)
            continue
        runs = list(BACKTICK_RUN.finditer(line))
        next_run: dict[int, int] = {}
        partners = {}
        escaped_partners = {}
        for index in range(len(runs) - 1, -1, -1):
            size = len(runs[index].group())
            if size in next_run:
                partners[index] = next_run[size]
            if size > 1 and size - 1 in next_run:
                escaped_partners[index] = next_run[size - 1]
            next_run[size] = index
        index = 0
        cursor = 0
        while index < len(runs):
            opener = runs[index]
            backslashes = 0
            pos = opener.start() - 1
            while pos >= cursor and line[pos] == "\\":
                backslashes += 1
                pos -= 1
            candidates = escaped_partners if backslashes % 2 else partners
            if index not in candidates:
                index += 1
                cursor = opener.end()
                continue
            closing = candidates[index]
            content = line[opener.end() : runs[closing].start()]
            if (
                len(content) >= 3
                and content[0] == content[-1] == " "
                and content[1] not in " `"
                and content[-2] not in " `"
            ):
                result.append(number)
            cursor = runs[closing].end()
            index = closing + 1
    return result


def has_template_syntax(content: bytes) -> bool:
    return b"{%" in content or b"{{" in content


def process_files(files: list[str], mode: Mode, dry_run: bool = False) -> ProcessingResult:
    """Process files according to the specified mode"""
    tools_used: list[str] = []
    errors: list[str] = []
    not_checked: list[str] = []
    unavailable: list[str] = []
    vanished: set[str] = set()

    def report_vanished() -> None:
        for file in sorted(vanished):
            logger.warning(f"{file} disappeared during the run; it was not checked")
            not_checked.append(f"{file}: disappeared during the run")

    # Expand directories to files
    expanded_files = []
    for file_or_dir in files:
        if os.path.islink(file_or_dir):
            logger.warning(f"Path {file_or_dir} is a symbolic link, skipping")
            continue

        if not os.path.exists(file_or_dir):
            logger.warning(f"Path {file_or_dir} does not exist, skipping")
            continue

        if os.path.isdir(file_or_dir):
            discovered = discover_files_in_directory(file_or_dir)
            if discovered:
                logger.info(f"Discovered {len(discovered)} supported files in {file_or_dir}")
                expanded_files.extend(discovered)
            else:
                logger.warning(f"No supported files found in directory {file_or_dir}")
        else:
            expanded_files.append(file_or_dir)

    if not dry_run:
        findings: list[str] = []
        padding_warnings: list[str] = []
        surviving = []
        for file in expanded_files:
            try:
                content = Path(file).read_bytes()
            except FileNotFoundError:
                vanished.add(file)
                continue
            surviving.append(file)
            findings.extend(
                f"{file}:{line}: conflict marker" for line in find_conflict_marker_lines(content)
            )
            if Path(file).suffix.lower() == ".md" and (b"` " in content or b" `" in content):
                lines = find_padded_code_spans(content.decode("utf-8", errors="replace"))
                if lines:
                    padding_warnings.append(
                        f"{file}:{lines[0]}: {len(lines)} code span(s) will lose padding when "
                        "formatted (CommonMark trims one space from each end); "
                        "double the spaces to keep it"
                    )
        expanded_files = surviving
        if findings:
            report_vanished()
            for finding in findings:
                print(finding, file=sys.stderr)
            return ProcessingResult(
                files_processed=0,
                exit_code=1,
                tools_used=[],
                errors=findings,
                not_checked=not_checked,
                unavailable=[],
            )
        for warning in padding_warnings:
            print(warning, file=sys.stderr)

    # Group files by their file extension
    file_groups: dict[str, list[str]] = {}
    # Track which extensions we've already warned about
    warned_extensions: set[str] = set()

    for file in expanded_files:
        file_path = Path(file)
        ext = file_path.suffix.lower()

        # Handle special cases for file mapping
        mapped_ext = ext

        # Special case: Jinja HTML files have no adapter; keep them away from Prettier
        if file_path.name.lower().endswith(JINJA_HTML_SUFFIX):
            mapped_ext = JINJA_HTML_SUFFIX

        if mapped_ext == ".html" and has_template_syntax(file_path.read_bytes()):
            warning = f"{file}: template syntax in .html; rename to .jinja.html or .j2"
            not_checked.append(warning)
            logger.warning(warning)
            continue

        # Special case: Justfile files
        if file_path.name.lower() in JUSTFILE_NAMES:
            mapped_ext = "justfile"
        elif file_path.name.lower() in MAKEFILE_NAMES:
            mapped_ext = "makefile"

        # Special case: GitHub Actions workflow files
        if ext in [".yml", ".yaml"] and ".github/workflows" in str(file_path):
            mapped_ext = ".github-workflow"

        # Check if we have configuration for this extension based on mode.
        has_config = False
        if mode == Mode.LINT:
            has_config = mapped_ext in LINTER_MAP
        elif mode == Mode.FORMAT:
            has_config = mapped_ext in FORMATTER_MAP
        elif mode == Mode.BOTH:
            has_config = mapped_ext in LINTER_MAP or mapped_ext in FORMATTER_MAP

        if has_config:
            if mapped_ext not in file_groups:
                file_groups[mapped_ext] = []
            file_groups[mapped_ext].append(file)
        else:
            not_checked.append(f"{file}: no adapter for {mode.value}")
            # Only warn once per extension, and skip known unformattable types
            if (
                mapped_ext not in warned_extensions
                and mapped_ext not in ALWAYS_UNFORMATTABLE_EXTENSIONS
            ):
                logger.warning(
                    f"No adapter configured for extension {mapped_ext} in {mode.value} mode. "
                    "This file was not checked."
                )
                warned_extensions.add(mapped_ext)

    # Check if any files will be processed
    if not file_groups:
        report_vanished()
        logger.info("No supported files provided, no files were checked")
        return ProcessingResult(
            files_processed=0,
            exit_code=0,
            tools_used=[],
            errors=[],
            not_checked=not_checked,
            unavailable=unavailable,
        )

    # Batch commands by their command signature to avoid duplicate runs
    lint_batches: dict[CommandSignature, list[str]] = {}
    format_batches: dict[CommandSignature, list[str]] = {}

    # Collect all commands that would be run
    for ext, file_list in file_groups.items():
        # Process linting commands
        if mode in [Mode.LINT, Mode.BOTH] and ext in LINTER_MAP:
            for linter_cmd in LINTER_MAP[ext]:
                if linter_cmd.available():
                    _add_command_batch(lint_batches, linter_cmd, file_list)
                    break  # Only use the first available command

        # Process formatting commands
        if mode in [Mode.FORMAT, Mode.BOTH] and ext in FORMATTER_MAP:
            for formatter_cmd in FORMATTER_MAP[ext]:
                if formatter_cmd.available():
                    _add_command_batch(format_batches, formatter_cmd, file_list)
                    break  # Only use the first available command

    for selector, file_list in file_groups.items():
        unavailable_operations = []
        if (
            mode in [Mode.LINT, Mode.BOTH]
            and selector in LINTER_MAP
            and not any(command.available() for command in LINTER_MAP[selector])
        ):
            unavailable_operations.append("lint")
        if (
            mode in [Mode.FORMAT, Mode.BOTH]
            and selector in FORMATTER_MAP
            and not any(command.available() for command in FORMATTER_MAP[selector])
        ):
            unavailable_operations.append("format")
        if unavailable_operations:
            operations = ", ".join(unavailable_operations)
            unavailable.append(
                f"{selector}: {operations} ({len(file_list)} "
                f"{'file' if len(file_list) == 1 else 'files'})"
            )
            not_checked.extend(f"{file}: no available tool for {operations}" for file in file_list)
            logger.warning(f"No available tool for {selector} {operations}; files were not checked")

    # Track tools used
    command_batches = list(format_batches.items()) + list(lint_batches.items())
    for cmd_signature, _ in command_batches:
        cmd = cmd_signature[0]
        if cmd not in tools_used:
            tools_used.append(cmd)

    # Count files processed (unique files across all batches)
    all_files = set()
    for _, file_list in command_batches:
        all_files.update(file_list)
    files_processed = len(all_files)

    # Handle dry-run mode
    if dry_run:
        print("Dry run - commands that would be executed:")
        phase_batches = []
        if format_batches:
            phase_batches.append(("format", format_batches))
        if lint_batches:
            phase_batches.append(("lint", lint_batches))
        for phase_name, batches in phase_batches:
            print(f"{phase_name}:")
            for cmd_signature, file_list in batches.items():
                print(f"  {_render_command(cmd_signature, file_list)}")
        return ProcessingResult(
            files_processed=files_processed,
            exit_code=0,
            tools_used=tools_used,
            errors=[],
            not_checked=not_checked,
            unavailable=unavailable,
        )

    checked_versions: set[str] = set()
    check_tool_versions(format_batches, checked_versions)
    exit_code, format_errors, dropped = _execute_format_phase(format_batches)
    vanished.update(dropped)
    errors.extend(format_errors)
    if exit_code == 0:
        for signature, batch_files in lint_batches.items():
            survivors = [file for file in batch_files if os.path.exists(file)]
            vanished.update(set(batch_files) - set(survivors))
            lint_batches[signature] = survivors
        lint_batches = {signature: files for signature, files in lint_batches.items() if files}
        check_tool_versions(lint_batches, checked_versions)
        for pass_number in range(1, MAX_FORMAT_PASSES + 1):
            before = _snapshot_file_contents(lint_batches) if mode == Mode.BOTH else {}
            exit_code, errors, dropped = _execute_command_phase(lint_batches, "lint")
            vanished.update(dropped)
            if mode != Mode.BOTH:
                break
            changed, missing = compare_snapshots(before, _snapshot_file_contents(lint_batches))
            vanished.update(missing)
            if not changed:
                break
            if pass_number == MAX_FORMAT_PASSES:
                error = (
                    f"Linters did not stabilise after {MAX_FORMAT_PASSES} passes: "
                    f"{', '.join(sorted(changed))}"
                )
                logger.error(error)
                exit_code, errors = 1, [error]
                break
            changed_batches = {
                signature: [file for file in batch if file in changed]
                for signature, batch in format_batches.items()
                if any(file in changed for file in batch)
            }
            exit_code, errors, dropped = _execute_format_phase(changed_batches)
            vanished.update(dropped)
            if exit_code != 0:
                break
            lint_batches = {
                signature: [file for file in batch if file not in vanished]
                for signature, batch in lint_batches.items()
                if any(file not in vanished for file in batch)
            }

    report_vanished()
    return ProcessingResult(
        files_processed=files_processed,
        exit_code=exit_code,
        tools_used=tools_used,
        errors=errors,
        not_checked=not_checked,
        unavailable=unavailable,
    )


def analyze_project_files(directory: str = ".") -> dict[str, set[str]]:
    """Analyze project files and return found extensions and their tools"""
    found_extensions = set()

    # Discover all files in the project
    all_files = discover_files_in_directory(directory)

    # Extract extensions and special cases
    for file_path_str in all_files:
        file_path = Path(file_path_str)
        ext = file_path.suffix.lower()
        file_name = file_path.name.lower()

        # Handle special cases
        if file_name.endswith(JINJA_HTML_SUFFIX):
            found_extensions.add(JINJA_HTML_SUFFIX)
        elif file_name in JUSTFILE_NAMES:
            found_extensions.add("justfile")
        elif file_name in MAKEFILE_NAMES:
            found_extensions.add("makefile")
        elif ext in [".yml", ".yaml"] and ".github/workflows" in str(file_path):
            found_extensions.add(".github-workflow")
        elif ext:
            found_extensions.add(ext)

    # Group by available vs missing tools
    result = {
        "available_linters": set(),
        "missing_linters": set(),
        "available_formatters": set(),
        "missing_formatters": set(),
        "found_extensions": found_extensions,
    }

    for ext in found_extensions:
        # Check linters
        if ext in LINTER_MAP:
            available_linter = None
            for linter_cmd in LINTER_MAP[ext]:
                if linter_cmd.available():
                    available_linter = linter_cmd
                    break

            if available_linter:
                result["available_linters"].add(ext)
            else:
                result["missing_linters"].add(ext)

        # Check formatters
        if ext in FORMATTER_MAP:
            available_formatter = None
            for formatter_cmd in FORMATTER_MAP[ext]:
                if formatter_cmd.available():
                    available_formatter = formatter_cmd
                    break

            if available_formatter:
                result["available_formatters"].add(ext)
            else:
                result["missing_formatters"].add(ext)

    return result


def get_install_commands(platform_info: dict[str, Any]) -> dict[str, str]:
    """Get installation commands for tools based on platform information"""
    system = platform_info["system"]
    distribution = platform_info.get("distribution")

    # Base installation commands - these work across platforms
    install_commands = {
        "ruff": "pip install ruff",
        "black": "pip install black",
        "eslint": "npm install -g eslint",
        "prettier": "npm install -g prettier",
        "mdformat": "uv tool install mdformat --with mdformat-gfm --with mdformat-frontmatter",
        "tsc": "npm install -g typescript",
        "rubocop": "gem install rubocop",
        "php-cs-fixer": "composer global require friendsofphp/php-cs-fixer",
        "yamllint": "pip install yamllint",
        "mbake": "pip install mbake",
        "tombi": "pip install tombi",
        "just": "cargo install just",
    }

    # Platform-specific commands
    if system == "darwin":
        install_commands.update(
            {
                "gofmt": "brew install go",
                "rustfmt": "brew install rust",
                "shellcheck": "brew install shellcheck",
                "shfmt": "brew install shfmt",
                "terraform": "brew install terraform",
                "tflint": "brew install tflint",
                "actionlint": "brew install actionlint",
                "just": "brew install just",
            }
        )
    elif system == "linux" and distribution:
        if distribution in ["ubuntu", "debian"]:
            # Ubuntu/Debian package manager commands
            install_commands.update(
                {
                    "gofmt": "sudo apt install golang-go",
                    "rustfmt": "sudo apt install rustc",
                    "shellcheck": "sudo apt install shellcheck",
                    "shfmt": "go install mvdan.cc/sh/v3/cmd/shfmt@latest",
                    "terraform": "https://terraform.io/downloads",
                    "tflint": (
                        "curl -s https://raw.githubusercontent.com/terraform-linters/tflint/"
                        "master/install_linux.sh | bash"
                    ),
                    "actionlint": "go install github.com/rhysd/actionlint@latest",
                    "eslint": "sudo apt install npm && npm install -g eslint",
                    "prettier": "sudo apt install npm && npm install -g prettier",
                    "tsc": "sudo apt install npm && npm install -g typescript",
                }
            )
        elif distribution in ["fedora", "rhel", "centos"]:
            # Fedora/RHEL/CentOS package manager commands
            pkg_manager = "dnf" if distribution == "fedora" else "yum"
            install_commands.update(
                {
                    "gofmt": f"sudo {pkg_manager} install golang",
                    "rustfmt": f"sudo {pkg_manager} install rust",
                    "shellcheck": f"sudo {pkg_manager} install ShellCheck",
                    "shfmt": "go install mvdan.cc/sh/v3/cmd/shfmt@latest",
                    "terraform": "https://terraform.io/downloads",
                    "tflint": (
                        "curl -s https://raw.githubusercontent.com/terraform-linters/tflint/"
                        "master/install_linux.sh | bash"
                    ),
                    "actionlint": "go install github.com/rhysd/actionlint@latest",
                    "eslint": f"sudo {pkg_manager} install npm && npm install -g eslint",
                    "prettier": f"sudo {pkg_manager} install npm && npm install -g prettier",
                    "tsc": f"sudo {pkg_manager} install npm && npm install -g typescript",
                }
            )
        elif distribution == "arch":
            # Arch Linux package manager commands
            install_commands.update(
                {
                    "gofmt": "sudo pacman -S go",
                    "rustfmt": "sudo pacman -S rust",
                    "shellcheck": "sudo pacman -S shellcheck",
                    "shfmt": "go install mvdan.cc/sh/v3/cmd/shfmt@latest",
                    "terraform": "sudo pacman -S terraform",
                    "tflint": "yay -S tflint-bin",  # AUR package
                    "actionlint": "go install github.com/rhysd/actionlint@latest",
                    "eslint": "sudo pacman -S npm && npm install -g eslint",
                    "prettier": "sudo pacman -S npm && npm install -g prettier",
                    "tsc": "sudo pacman -S npm && npm install -g typescript",
                }
            )
        elif distribution == "opensuse":
            # openSUSE package manager commands
            install_commands.update(
                {
                    "gofmt": "sudo zypper install go",
                    "rustfmt": "sudo zypper install rust",
                    "shellcheck": "sudo zypper install ShellCheck",
                    "shfmt": "go install mvdan.cc/sh/v3/cmd/shfmt@latest",
                    "terraform": "https://terraform.io/downloads",
                    "tflint": (
                        "curl -s https://raw.githubusercontent.com/terraform-linters/tflint/"
                        "master/install_linux.sh | bash"
                    ),
                    "actionlint": "go install github.com/rhysd/actionlint@latest",
                    "eslint": "sudo zypper install npm && npm install -g eslint",
                    "prettier": "sudo zypper install npm && npm install -g prettier",
                    "tsc": "sudo zypper install npm && npm install -g typescript",
                }
            )
        elif distribution == "alpine":
            # Alpine Linux package manager commands
            install_commands.update(
                {
                    "gofmt": "sudo apk add go",
                    "rustfmt": "sudo apk add rust",
                    "shellcheck": "sudo apk add shellcheck",
                    "shfmt": "go install mvdan.cc/sh/v3/cmd/shfmt@latest",
                    "terraform": "https://terraform.io/downloads",
                    "tflint": (
                        "curl -s https://raw.githubusercontent.com/terraform-linters/tflint/"
                        "master/install_linux.sh | bash"
                    ),
                    "actionlint": "go install github.com/rhysd/actionlint@latest",
                    "eslint": "sudo apk add npm && npm install -g eslint",
                    "prettier": "sudo apk add npm && npm install -g prettier",
                    "tsc": "sudo apk add npm && npm install -g typescript",
                }
            )
        else:
            # Generic Linux fallback
            install_commands.update(
                {
                    "gofmt": "install Go from https://golang.org/dl/",
                    "rustfmt": "install Rust from https://rustup.rs/",
                    "shellcheck": "install ShellCheck from https://github.com/koalaman/shellcheck",
                    "shfmt": "go install mvdan.cc/sh/v3/cmd/shfmt@latest",
                    "terraform": "https://terraform.io/downloads",
                    "tflint": "https://github.com/terraform-linters/tflint",
                    "actionlint": "go install github.com/rhysd/actionlint@latest",
                }
            )
    else:
        # Generic fallback for other systems
        install_commands.update(
            {
                "gofmt": "install Go from https://golang.org/dl/",
                "rustfmt": "install Rust from https://rustup.rs/",
                "shellcheck": "install ShellCheck from https://github.com/koalaman/shellcheck",
                "shfmt": "go install mvdan.cc/sh/v3/cmd/shfmt@latest",
                "terraform": "https://terraform.io/downloads",
                "tflint": "https://github.com/terraform-linters/tflint",
                "actionlint": "go install github.com/rhysd/actionlint@latest",
            }
        )

    return install_commands


def get_tool_suggestions(extensions: set[str]) -> dict[str, list[str]]:
    """Get tool installation suggestions for missing extensions"""
    suggestions = {}
    platform_info = get_platform_info()

    # Get platform-specific installation commands
    install_commands = get_install_commands(platform_info)

    for ext in extensions:
        adapter = ADAPTER_CATALOGUE.get(ext)
        if adapter:
            ext_suggestions = []
            for tool in adapter.suggestion_tools:
                if not is_command_available(tool):
                    install_cmd = install_commands.get(tool, f"install {tool}")
                    ext_suggestions.append(f"{tool}: {install_cmd}")

            if ext_suggestions:
                suggestions[ext] = ext_suggestions

    return suggestions


def suggest_tools(quiet: bool = False) -> int:
    """Analyze project and suggest missing tools"""
    if not quiet:
        print("Analyzing project files...")

    # Get platform information
    platform_info = get_platform_info()

    # Show platform information
    if not quiet:
        if platform_info["system"] == "linux" and platform_info["distribution"]:
            platform_name = platform_info.get("pretty_name", platform_info["name"])
            if platform_name:
                print(f"Detected platform: {platform_name}")
            else:
                print(f"Detected platform: Linux ({platform_info['distribution']})")
        elif platform_info["system"] == "darwin":
            print("Detected platform: macOS")
        elif platform_info["system"] == "windows":
            print("Detected platform: Windows")

    analysis = analyze_project_files()
    found_extensions = analysis["found_extensions"]

    if not found_extensions:
        if not quiet:
            print("No supported files found in project.")
        return 0

    if not quiet:
        print(f"\nFound file types: {', '.join(sorted(found_extensions))}")

    # Show what's already available
    if not quiet and (analysis["available_linters"] or analysis["available_formatters"]):
        print("\nAvailable tools:")
        all_available = analysis["available_linters"] | analysis["available_formatters"]
        for ext in sorted(all_available):
            tools = []
            if ext in LINTER_MAP:
                for linter_cmd in LINTER_MAP[ext]:
                    if linter_cmd.available():
                        cmd, _ = linter_cmd.command([])
                        tools.append(cmd)
                        break
            if ext in FORMATTER_MAP:
                for formatter_cmd in FORMATTER_MAP[ext]:
                    if formatter_cmd.available():
                        cmd, _ = formatter_cmd.command([])
                        if cmd not in tools:
                            tools.append(cmd)
                        break
            print(f"  {ext}: {', '.join(tools)}")

    # Show suggested installations
    missing_extensions = analysis["missing_linters"] | analysis["missing_formatters"]

    if missing_extensions:
        if not quiet:
            # Show platform-specific header
            if platform_info["system"] == "linux" and platform_info["distribution"]:
                platform_name = platform_info.get("pretty_name", platform_info["name"])
                if platform_name:
                    print(f"\nSuggested tool installations for {platform_name}:")
                else:
                    distribution = platform_info["distribution"]
                    print(f"\nSuggested tool installations for Linux ({distribution}):")
            else:
                print("\nSuggested tool installations:")

            suggestions = get_tool_suggestions(missing_extensions)

            for ext in sorted(suggestions.keys()):
                print(f"\n  {ext} files:")
                for suggestion in suggestions[ext]:
                    print(f"    {suggestion}")

            # Add helpful notes for Linux users
            if platform_info["system"] == "linux":
                print("\nInstallation notes:")
                print("  - Some tools may require additional setup (e.g., adding to PATH)")
                print("  - For Go tools, ensure Go is installed and GOPATH is configured")
                print("  - For npm tools, ensure Node.js and npm are installed")
                print("  - For pip tools, ensure Python and pip are installed")
                print("  - For cargo tools, ensure Rust is installed")
    elif not quiet:
        print("\nAll recommended tools are already available!")

    return 0


def docker_run(
    args: list[str],
    pull_always: bool = False,
    build_local: bool = False,
    custom_image: str | None = None,
) -> int:
    """Run taidy in Docker container with all tools pre-installed

    Args:
        args: Arguments to pass to taidy inside the container
        pull_always: Always pull the latest image, even if exists locally
        build_local: Build the image locally instead of pulling from registry
        custom_image: Custom Docker image name/tag to use
    """
    # Use custom image or default to GitHub Container Registry image
    docker_image = custom_image or "ghcr.io/singletoned/taidy:latest"

    # Check if Docker is available
    if not is_command_available("docker"):
        print("Error: Docker is not installed or not available in PATH.", file=sys.stderr)
        print("Please install Docker to use this feature.", file=sys.stderr)
        return 1

    # Handle image acquisition
    try:
        # If building locally, use local Dockerfile
        if build_local:
            local_image = "taidy:latest"
            print("Building Docker image locally from Dockerfile...", file=sys.stderr)
            print("This may take several minutes...", file=sys.stderr)
            build_result = subprocess.run(
                ["docker", "build", "-t", local_image, "."],
                cwd=os.getcwd(),
                check=False,
                stdout=sys.stderr,
            )

            if build_result.returncode != 0:
                print("Error: Failed to build Docker image.", file=sys.stderr)
                return 1

            print(f"Successfully built local image '{local_image}'", file=sys.stderr)
            docker_image = local_image
        else:
            # Check if image exists locally
            inspect_result = subprocess.run(
                ["docker", "image", "inspect", docker_image],
                capture_output=True,
                text=True,
                check=False,
            )
            image_exists = inspect_result.returncode == 0

            # Pull image if it doesn't exist or if pull_always is set
            if not image_exists or pull_always:
                action = "Pulling latest" if pull_always else "Downloading"
                print(f"{action} Docker image from GitHub Container Registry...", file=sys.stderr)
                print(f"Image: {docker_image}", file=sys.stderr)
                pull_result = subprocess.run(
                    ["docker", "pull", docker_image], check=False, stdout=sys.stderr
                )

                if pull_result.returncode != 0:
                    print(f"Error: Failed to pull Docker image '{docker_image}'.", file=sys.stderr)
                    print("\nYou can try:", file=sys.stderr)
                    print(
                        "  1. Run 'taidy docker --build-local .' to build locally", file=sys.stderr
                    )
                    print("  2. Check your internet connection", file=sys.stderr)
                    print(
                        "  3. Verify the image exists at "
                        "https://github.com/Singletoned/tAIdy/pkgs/container/taidy",
                        file=sys.stderr,
                    )
                    return 1

                print(f"Successfully pulled image '{docker_image}'", file=sys.stderr)
            else:
                print(f"Using cached Docker image '{docker_image}'", file=sys.stderr)

    except (OSError, subprocess.SubprocessError) as error:
        print(f"Error preparing Docker image: {error}", file=sys.stderr)
        return 1

    # Get current working directory for mounting
    current_dir = os.getcwd()

    # Build Docker command
    docker_cmd = [
        "docker",
        "run",
        "--rm",  # Remove container after run
        "-v",
        f"{current_dir}:/workspace",  # Mount current directory
        "-w",
        "/workspace",  # Set working directory
        docker_image,
    ] + args

    print("Running taidy in Docker container...", file=sys.stderr)
    args_str = " ".join(args)
    print(
        f"Command: docker run --rm -v {current_dir}:/workspace "
        f"-w /workspace {docker_image} {args_str}",
        file=sys.stderr,
    )

    # Execute the Docker command
    try:
        result = subprocess.run(docker_cmd, check=False)
        return result.returncode
    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        return 130
    except (OSError, subprocess.SubprocessError) as error:
        print(f"Error running Docker container: {error}", file=sys.stderr)
        return 1


def split_global_flags(args: list[str]) -> tuple[list[str], list[str]]:
    flags = {"--verbose", "-q", "--quiet", "--json", "--dry-run"}
    return [arg for arg in args if arg in flags], [arg for arg in args if arg not in flags]


def main() -> None:
    """Main entry point"""
    # Make bootstrapped tools available on PATH before anything else
    _add_bootstrapped_paths()

    global_flags, filtered_args = split_global_flags(sys.argv[1:])
    verbose = "--verbose" in global_flags
    json_output = "--json" in global_flags
    quiet = json_output or "-q" in global_flags or "--quiet" in global_flags
    dry_run = "--dry-run" in global_flags
    for arg in filtered_args:
        if arg in ["-h", "--help"]:
            show_help()
            sys.exit(0)
        if arg == "--version":
            show_version()
            sys.exit(0)

    # Setup logging with parsed flags
    setup_logging(verbose=verbose, quiet=quiet)

    if len(filtered_args) < 1:
        show_usage()
        sys.exit(2)

    # Parse command and files
    mode = Mode.BOTH
    files = []

    if filtered_args[0] == "lint":
        mode = Mode.LINT
        if len(filtered_args) < 2:
            show_usage()
            sys.exit(2)
        files = filtered_args[1:]
    elif filtered_args[0] == "format":
        mode = Mode.FORMAT
        if len(filtered_args) < 2:
            show_usage()
            sys.exit(2)
        files = filtered_args[1:]
    elif filtered_args[0] == "security":
        from taidy.security import SecurityScanFailed, format_summary, report_to_json, run_security

        if len(filtered_args) != 2:
            show_usage()
            sys.exit(2)
        try:
            findings, errors = run_security(filtered_args[1])
        except SecurityScanFailed as error:
            print(error, file=sys.stderr)
            sys.exit(1)
        print(report_to_json(findings, errors) if json_output else format_summary(findings, errors))
        sys.exit(0)
    elif filtered_args[0] == "suggest":
        exit_code = suggest_tools(quiet=quiet)
        sys.exit(exit_code)
    elif filtered_args[0] == "bootstrap":
        exit_code = bootstrap()
        sys.exit(exit_code)
    elif filtered_args[0] == "docker":
        # Parse docker-specific flags
        docker_args = filtered_args[1:]
        pull_always = False
        build_local = False
        custom_image = None
        taidy_args = []

        i = 0
        while i < len(docker_args):
            arg = docker_args[i]
            if arg == "--pull-always":
                pull_always = True
            elif arg == "--build-local":
                build_local = True
            elif arg == "--image":
                if i + 1 >= len(docker_args):
                    print("Error: --image flag requires an argument", file=sys.stderr)
                    sys.exit(2)
                custom_image = docker_args[i + 1]
                i += 1  # Skip the next arg
            else:
                taidy_args.append(arg)
            i += 1

        if len(taidy_args) < 1:
            show_usage()
            sys.exit(2)

        exit_code = docker_run(
            global_flags + taidy_args,
            pull_always=pull_always,
            build_local=build_local,
            custom_image=custom_image,
        )
        sys.exit(exit_code)
    else:
        # No subcommand, treat first arg as file
        mode = Mode.BOTH
        files = filtered_args

    result = process_files(files, mode, dry_run=dry_run)

    if json_output:
        print(json.dumps(result.to_dict()))
    elif result.unavailable:
        print("Unavailable recognized file groups: " + "; ".join(result.unavailable))
        print("Run `taidy suggest` for installation guidance.")
    sys.exit(result.exit_code)


if __name__ == "__main__":
    main()
