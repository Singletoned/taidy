from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from taidy.cli import discover_files_in_directory, is_command_available


@dataclass(frozen=True)
class Finding:
    tool: str
    rule: str
    file: str
    line: int | None
    message: str


@dataclass(frozen=True)
class ScanError:
    tool: str
    file: str
    message: str


class SecurityScanFailed(Exception):
    pass


def parse_bandit_report(report: dict[str, Any]) -> tuple[list[Finding], list[ScanError]]:
    try:
        findings = [
            Finding(
                "bandit", item["test_id"], item["filename"], item["line_number"], item["issue_text"]
            )
            for item in report["results"]
        ]
        errors = [
            ScanError("bandit", item["filename"], item["reason"]) for item in report["errors"]
        ]
    except KeyError as error:
        raise ValueError(f"Missing bandit report key: {error.args[0]}") from error
    return findings, errors


def report_to_json(findings: list[Finding], errors: list[ScanError]) -> str:
    return json.dumps(
        {
            "findings": [asdict(item) for item in findings],
            "errors": [asdict(item) for item in errors],
        }
    )


def format_summary(findings: list[Finding], errors: list[ScanError]) -> str:
    def clean(value: str) -> str:
        return "".join(
            " " if char in "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029" else char for char in value
        )

    lines = []
    for item in findings:
        location = clean(item.file) + (f":{item.line}" if item.line is not None else "")
        lines.append(f"{location}: {clean(item.tool)} {clean(item.rule)} {clean(item.message)}")
    for error in errors:
        lines.append(
            f"{clean(error.file)}: {clean(error.tool)} could not scan: {clean(error.message)}"
        )
    lines.append(f"{len(findings)} findings, {len(errors)} errors")
    return "\n".join(lines)


def run_security(path: str) -> tuple[list[Finding], list[ScanError]]:
    target = Path(path)
    if not target.exists():
        raise SecurityScanFailed(f"Path does not exist: {path}")
    files = (
        [name for name in discover_files_in_directory(path) if name.endswith(".py")]
        if target.is_dir()
        else [path]
        if path.endswith(".py")
        else []
    )
    if not files:
        return [], []
    if is_command_available("bandit"):
        command = ["bandit"]
    elif is_command_available("uvx"):
        command = ["uvx", "bandit"]
    else:
        raise SecurityScanFailed("bandit is needed; install it with uv tool install bandit")
    result = subprocess.run(
        command + ["-f", "json", "-q"] + files, capture_output=True, text=True, check=False
    )
    try:
        if result.returncode not in (0, 1):
            raise ValueError("bandit failed")
        report = json.loads(result.stdout)
    except ValueError as error:
        raise SecurityScanFailed(
            f"bandit exit code {result.returncode}\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        ) from error
    try:
        return parse_bandit_report(report)
    except ValueError as error:
        raise SecurityScanFailed(str(error)) from error
