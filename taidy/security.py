from __future__ import annotations

import json
from dataclasses import asdict, dataclass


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


def parse_bandit_report(report: dict) -> tuple[list[Finding], list[ScanError]]:
    raise NotImplementedError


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
    for item in errors:
        lines.append(
            f"{clean(item.file)}: {clean(item.tool)} could not scan: {clean(item.message)}"
        )
    lines.append(f"{len(findings)} findings, {len(errors)} errors")
    return "\n".join(lines)


def run_security(path: str) -> tuple[list[Finding], list[ScanError]]:
    raise NotImplementedError
