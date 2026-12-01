"""Report rendering: human-readable text and machine-readable JSON."""

from __future__ import annotations

import json

from .findings import ScanResult

_SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


def render_text(result: ScanResult) -> str:
    """Render findings grouped by file, most severe first."""
    lines: list[str] = []
    findings = sorted(
        result.findings,
        key=lambda f: (f.file, _SEVERITY_ORDER[f.severity], f.line),
    )
    if not findings:
        lines.append("qnx-doctor: no findings — the project looks clean.")
    else:
        current_file = None
        for finding in findings:
            if finding.file != current_file:
                current_file = finding.file
                lines.append(f"\n{current_file}")
            location = f":{finding.line}" if finding.line else ""
            lines.append(
                f"  {location} [{finding.severity.upper()}] {finding.rule}: "
                f"{finding.message}"
            )
            if finding.suggestion:
                lines.append(f"      -> {finding.suggestion}")
    summary = result.summary()
    lines.append("")
    lines.append(
        f"Scanned {len(result.files_scanned)} file(s): "
        f"{summary['error']} error(s), {summary['warning']} warning(s), "
        f"{summary['info']} info note(s)."
    )
    return "\n".join(lines)


def render_json(result: ScanResult) -> str:
    """Render the full result as JSON."""
    payload = {
        "tool": "qnx-doctor",
        "files_scanned": sorted(result.files_scanned),
        "summary": result.summary(),
        "findings": [f.to_dict() for f in sorted(
            result.findings,
            key=lambda f: (f.file, _SEVERITY_ORDER[f.severity], f.line),
        )],
    }
    return json.dumps(payload, indent=2)
