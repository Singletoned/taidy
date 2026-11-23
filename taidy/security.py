from __future__ import annotations

from dataclasses import dataclass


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
    raise NotImplementedError


def format_summary(findings: list[Finding], errors: list[ScanError]) -> str:
    raise NotImplementedError


def run_security(path: str) -> tuple[list[Finding], list[ScanError]]:
    raise NotImplementedError
