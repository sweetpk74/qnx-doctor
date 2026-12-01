"""Project-wide checks (rules PJ001-PJ004).

These run once per scanned project root (a directory), after the per-file
checks: they answer "does this repo's QNX story hold together?" — including
the headline check that a README claiming QNX is backed by real QNX build
artifacts, which is what the hackathon rules require ("must genuinely build
for / run on QNX 8.0 — not merely that QNX 8.0 is named in the README").
"""

from __future__ import annotations

import os
import re

from .findings import Finding
from .rules import RULES

QNX_MARKERS = (
    "QNX_TARGET", "QNX_HOST", "qcc", "mkifs", "qtargets.mk",
    "MKFILES_ROOT", "CMAKE_SYSTEM_NAME QNX", "nto-qnx", "ntoaarch64",
    "ntox86_64", "procnto", "[virtual=", "[+script]",
)
README_NAMES = ("README.md", "README", "README.txt", "readme.md")
LICENSE_NAMES = ("LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE",
                 "COPYING", "UNLICENSE")


def check_project(root: str, scanned_files: list[str],
                  file_texts: dict[str, str]) -> list[Finding]:
    """Run PJ rules over one project root.

    scanned_files: relative paths of files the per-file checkers looked at.
    file_texts: relative path -> file contents (only for files we read).
    """
    findings: list[Finding] = []

    def add(rule_id: str, message: str) -> None:
        rule = RULES[rule_id]
        findings.append(Finding(rule_id, rule.severity, root, 0,
                                message, rule.suggestion))

    names = {os.path.basename(p) for p in scanned_files}
    rels = [p for p in scanned_files]

    readme = next((p for p in rels
                   if os.path.basename(p) in README_NAMES), None)
    has_license = any(os.path.basename(p) in LICENSE_NAMES for p in rels)
    # Also accept a LICENSE file at the root even if it was not scanned
    # (e.g. because the scan was limited to a subdirectory).
    if not has_license:
        has_license = any(os.path.exists(os.path.join(root, name))
                          for name in LICENSE_NAMES)
    has_readme = readme is not None or any(
        os.path.exists(os.path.join(root, name)) for name in README_NAMES)

    has_buildfile = any(p.endswith((".build", ".bld")) for p in rels)
    has_makefile = any(os.path.basename(p) in
                       ("Makefile", "makefile", "GNUmakefile")
                       or p.endswith(".mk") for p in rels)
    has_cmake = any(os.path.basename(p) == "CMakeLists.txt" for p in rels)

    # Does any scanned file contain a real QNX marker?
    substantiated = False
    for rel, text in file_texts.items():
        if any(marker in text for marker in QNX_MARKERS):
            substantiated = True
            break
    if has_buildfile or has_makefile and substantiated:
        substantiated = True

    if readme is not None:
        readme_text = file_texts.get(readme, "")
        claims_qnx = bool(re.search(r"qnx", readme_text, re.IGNORECASE))
        if claims_qnx and not substantiated:
            add("PJ001",
                "README claims the project targets QNX, but no QNX build "
                "artifacts were found (no buildfile, no common.mk / "
                "qtargets.mk, no qcc / QNX_TARGET / mkifs reference, no QNX "
                "CMake toolchain).")
    if has_buildfile and not has_makefile and not has_cmake:
        add("PJ002",
            "Buildfile(s) are present but no Makefile or CMakeLists.txt "
            "exists, so nothing builds the binaries the image needs.")
    if not has_license:
        add("PJ003", "No LICENSE file at the project root; the open-source "
                     "license is not detectable.")
    if not has_readme:
        add("PJ004", "No README file at the project root.")
    return findings
