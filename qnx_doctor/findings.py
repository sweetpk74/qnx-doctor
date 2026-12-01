"""Finding and rule data model for qnx-doctor.

A Finding is one problem (or note) in one file, tied to a rule id.
Rules are documented in rules.py; the parser/check modules only emit
findings through the helpers here.
"""

from __future__ import annotations

from dataclasses import dataclass, field

SEVERITIES = ("error", "warning", "info")
SEVERITY_RANK = {"error": 3, "warning": 2, "info": 1}


@dataclass(frozen=True)
class Rule:
    """One documented check."""

    id: str
    severity: str
    title: str
    description: str
    suggestion: str
    reference: str = ""  # URL to the QNX doc that grounds this rule


@dataclass
class Finding:
    """One reported problem."""

    rule: str
    severity: str
    file: str
    line: int
    message: str
    suggestion: str = ""

    def to_dict(self) -> dict:
        return {
            "rule": self.rule,
            "severity": self.severity,
            "file": self.file,
            "line": self.line,
            "message": self.message,
            "suggestion": self.suggestion,
        }


@dataclass
class ScanResult:
    """Everything one scan produced."""

    files_scanned: list = field(default_factory=list)
    findings: list = field(default_factory=list)

    def summary(self) -> dict:
        counts = {"error": 0, "warning": 0, "info": 0}
        for finding in self.findings:
            counts[finding.severity] += 1
        return counts

    def worst_severity(self) -> str:
        """Highest severity present, or '' when clean."""
        worst = ""
        for finding in self.findings:
            if SEVERITY_RANK[finding.severity] > SEVERITY_RANK.get(worst, 0):
                worst = finding.severity
        return worst
