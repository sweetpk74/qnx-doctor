"""CMake / QNX toolchain checks (rules CM001-CM005).

Grounded in the real QNX 8.0 CMake toolchain shipped by QNX's public
sample projects, e.g. gitlab.com/qnx/projects/rpi-gpio
(qnx/build/aarch64-qnx.cmake):

    set(CMAKE_SYSTEM_NAME QNX)
    set(CMAKE_SYSTEM_VERSION 800)
    set(CMAKE_C_COMPILER qcc)
    set(CMAKE_C_COMPILER_TARGET gcc_ntoaarch64le)
    ...
"""

from __future__ import annotations

import re

from .findings import Finding
from .rules import RULES

SYSTEM_NAME_RE = re.compile(
    r"set\s*\(\s*CMAKE_SYSTEM_NAME\s+\"?([^\s\"\)]+)\"?\s*\)")
SYSTEM_VERSION_RE = re.compile(
    r"set\s*\(\s*CMAKE_SYSTEM_VERSION\s+\"?([^\s\"\)]+)\"?\s*\)")
C_COMPILER_RE = re.compile(
    r"set\s*\(\s*CMAKE_C_COMPILER\s+\"?([^\s\"\)]+)\"?\s*\)")
CXX_COMPILER_RE = re.compile(
    r"set\s*\(\s*CMAKE_CXX_COMPILER\s+\"?([^\s\"\)]+)\"?\s*\)")
INSTALL_RE = re.compile(r"^\s*install\s*\(", re.MULTILINE)
TOOLCHAIN_REF_RE = re.compile(
    r"CMAKE_TOOLCHAIN_FILE|toolchain", re.IGNORECASE)


def _strip_cmake_comments(text: str) -> str:
    return "\n".join(
        line.split("#", 1)[0] for line in text.splitlines()
    )


def check_cmakelists(path: str, text: str,
                     has_qnx_toolchain: bool) -> list[Finding]:
    """Check one CMakeLists.txt. has_qnx_toolchain says whether the project
    tree contains a QNX toolchain file (*-qnx.cmake / *qnx*.cmake)."""
    findings: list[Finding] = []
    display = path

    def add(rule_id: str, lineno: int, message: str) -> None:
        rule = RULES[rule_id]
        findings.append(Finding(rule_id, rule.severity, display, lineno,
                                message, rule.suggestion))

    body = _strip_cmake_comments(text)
    mentions_qnx = bool(re.search(r"qnx", body, re.IGNORECASE))

    if mentions_qnx and not has_qnx_toolchain:
        system = SYSTEM_NAME_RE.search(body)
        if not (system and system.group(1).upper() == "QNX"):
            add("CM001", 1,
                "This CMakeLists mentions QNX but the project has no QNX "
                "toolchain file and does not set CMAKE_SYSTEM_NAME to QNX.")

    # CM005 only applies to a CMakeLists that actually builds something:
    # aggregator files that only add_subdirectory() have no targets of their
    # own, so "no install() rules" is not a problem for them.
    builds_target = bool(re.search(r"add_(executable|library)\s*\(",
                                   body, re.IGNORECASE))
    if builds_target and not INSTALL_RE.search(body):
        add("CM005", 1,
            "No install() rules in this CMakeLists.txt; built binaries are "
            "never staged for the OS image.")

    return findings


def check_toolchain(path: str, text: str) -> list[Finding]:
    """Check one *.cmake toolchain file."""
    findings: list[Finding] = []
    display = path

    def add(rule_id: str, lineno: int, message: str) -> None:
        rule = RULES[rule_id]
        findings.append(Finding(rule_id, rule.severity, display, lineno,
                                message, rule.suggestion))

    body = _strip_cmake_comments(text)
    name = SYSTEM_NAME_RE.search(body)
    if name and name.group(1).upper() != "QNX":
        add("CM002", _line_of(body, name.start()),
            f"Toolchain sets CMAKE_SYSTEM_NAME to '{name.group(1)}', not QNX.")
    if name and not SYSTEM_VERSION_RE.search(body):
        add("CM003", 1,
            "Toolchain does not set CMAKE_SYSTEM_VERSION (800 for QNX SDP 8.0).")

    for pattern, label in ((C_COMPILER_RE, "C"), (CXX_COMPILER_RE, "C++")):
        compiler = pattern.search(body)
        if compiler:
            value = compiler.group(1)
            base = value.rsplit("/", 1)[-1]
            if base not in ("qcc", "q++", "QCC"):
                add("CM004", _line_of(body, compiler.start()),
                    f"Toolchain sets the {label} compiler to '{value}', not "
                    "qcc/QCC.")
    return findings


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1
