"""QNX Makefile / common.mk checks (rules MK001-MK011).

Grounded in the QNX SDP 8.0 Programmer's Guide ("A single application",
"The qconfig.mk include file") and in the real common.mk files shipped by
public QNX projects (e.g. LeanOpenQNX, gitlab.com/qnx/projects).

The canonical common.mk is:

    ifndef QCONFIG
    QCONFIG=qconfig.mk
    endif
    include $(QCONFIG)
    INSTALLDIR=usr/bin
    define PINFO
    PINFO DESCRIPTION=...
    endef
    NAME=...
    ...
    include $(MKFILES_ROOT)/qtargets.mk

Note: NAME is optional in common.mk — the recursive makefile system derives
it from the directory name when it is absent, so a missing NAME is NOT
flagged (real QNX sample projects omit it).
"""

from __future__ import annotations

import os
import re

from .findings import Finding
from .rules import QCC_VARIANTS, RULES

QCONFIG_GUARD_RE = re.compile(
    r"ifndef\s+QCONFIG\s*\n\s*QCONFIG\s*=\s*qconfig\.mk\s*\n\s*endif",
    re.MULTILINE,
)
QTARGETS_INCLUDE_RE = re.compile(
    r"include\s+\$\(MKFILES_ROOT\)/qtargets\.mk"
)
QCONFIG_INCLUDE_RE = re.compile(r"include\s+\$\(QCONFIG\)")
# NOTE: these patterns are line-anchored, so they use [ \t]* (never \s*):
# \s matches newlines, and an empty assignment such as "USEFILE=" at the
# end of a line would otherwise swallow the NEXT line as its value.
CCFLAGS_RE = re.compile(r"^[ \t]*CCFLAGS[ \t]*\+?=[ \t]*(.*)$", re.MULTILINE)
INSTALLDIR_RE = re.compile(r"^[ \t]*INSTALLDIR[ \t]*[:?+]?=[ \t]*\S+",
                           re.MULTILINE)
PINFO_RE = re.compile(r"^[ \t]*define[ \t]+PINFO\b", re.MULTILINE)
CLEAN_TARGET_RE = re.compile(r"^clean[ \t]*:", re.MULTILINE)
USEFILE_RE = re.compile(r"^[ \t]*USEFILE[ \t]*\+?=[ \t]*(.+?)[ \t]*$",
                        re.MULTILINE)
QCC_VARIANT_RE = re.compile(r"qcc[ \t]+-V[ \t]*([^\s\"']+)")
HARDCODED_SDP_RE = re.compile(
    r"(?i)(/opt/qnx\d+|/usr/qnx\d+|/home/[^\s]*qnx\d+|c:\\\\qnx\d+|c:/qnx\d+)"
)
# MK006 fires only when a compiler is really used: a CC/CXX assignment to a
# native compiler, or a recipe line (starts with a tab) invoking one. A bare
# word such as "ASSEMBLER_TYPE_x86 = gcc" is a variable value, not a compiler
# invocation, and must not fire.
CC_ASSIGN_RE = re.compile(
    r"^[ \t]*(CC|CXX)[ \t]*[:?+]?=[ \t]*(gcc|g\+\+|clang)\b")
RECIPE_CC_RE = re.compile(r"(?<![\w-])(gcc|g\+\+|clang)\b")
CPP_FLAGS_RE = re.compile(r"(-std=c\+\+|-stdlib=|-lang-c\+\+|-fcoroutines)")


def _strip_make_comments(text: str) -> list[str]:
    """Return logical lines with make comments removed (naive: '#' to EOL,
    except inside a variable assignment value it is still a comment in make).
    """
    out = []
    for line in text.splitlines():
        idx = line.find("#")
        if idx != -1:
            line = line[:idx]
        out.append(line)
    return out


def check_makefile(path: str, text: str) -> list[Finding]:
    """Run all MK rules over one Makefile / common.mk / .mk file."""
    findings: list[Finding] = []
    display = path
    is_common = os.path.basename(path) == "common.mk"

    def add(rule_id: str, lineno: int, message: str) -> None:
        rule = RULES[rule_id]
        findings.append(Finding(rule_id, rule.severity, display, lineno,
                                message, rule.suggestion))

    clean_lines = _strip_make_comments(text)
    body = "\n".join(clean_lines)

    if is_common:
        if not QTARGETS_INCLUDE_RE.search(body):
            add("MK001", 1,
                "common.mk does not include $(MKFILES_ROOT)/qtargets.mk; "
                "without it the QNX makefile system does nothing.")
        if not QCONFIG_GUARD_RE.search(body):
            add("MK002", 1,
                "common.mk is missing the QCONFIG guard block "
                "(ifndef QCONFIG / QCONFIG=qconfig.mk / endif) and the "
                "'include $(QCONFIG)' line.")
        if not INSTALLDIR_RE.search(body):
            add("MK004", 1,
                "INSTALLDIR is not set in common.mk; 'make install' has no "
                "defined destination.")
        if not PINFO_RE.search(body):
            add("MK010", 1,
                "No PINFO block in common.mk; the built package gets no "
                "description.")
        ccflags = CCFLAGS_RE.search(body)
        if ccflags and CPP_FLAGS_RE.search(ccflags.group(1)):
            add("MK003", _line_of(body, ccflags.start()),
                "CCFLAGS contains C++-only flags; in SDP 7.1+ CCFLAGS is "
                "passed to the C compiler only — use CXXFLAGS for C++ flags.")

    if QCONFIG_INCLUDE_RE.search(body) and not QCONFIG_GUARD_RE.search(body):
        add("MK008", _line_of(body, QCONFIG_INCLUDE_RE.search(body).start()),
            "include $(QCONFIG) appears without the 'ifndef QCONFIG' guard.")

    for match in HARDCODED_SDP_RE.finditer(body):
        add("MK005", _line_of(body, match.start()),
            f"Hardcoded absolute SDP path '{match.group(0)}'; use "
            "$(QNX_TARGET) / $(QNX_HOST) so the build works on any host.")

    # Native compiler used while the file also talks about QNX.
    mentions_qnx = ("QNX_TARGET" in body or "QNX_HOST" in body
                    or "qcc" in body or "MKFILES_ROOT" in body)
    if mentions_qnx:
        for lineno, line in enumerate(clean_lines, start=1):
            compiler = None
            assign = CC_ASSIGN_RE.match(line)
            if assign:
                compiler = assign.group(2)
            elif line.startswith("\t"):
                recipe = RECIPE_CC_RE.search(line)
                if recipe:
                    compiler = recipe.group(1)
            if compiler:
                add("MK006", lineno,
                    f"Native compiler '{compiler}' used in a QNX "
                    "makefile; use qcc for QNX targets.")

    for match in QCC_VARIANT_RE.finditer(body):
        variant = match.group(1)
        if "$(" in variant:
            continue  # variant comes from a variable; cannot judge statically
        if variant not in QCC_VARIANTS:
            add("MK007", _line_of(body, match.start()),
                f"Unknown qcc -V variant '{variant}'; known variants include "
                "gcc_ntoaarch64le, gcc_ntox86_64, gcc_ntoarmv7le.")

    # MK009: a Makefile with no 'clean' target. Only real Makefiles are
    # checked: .mk fragments (included by other makefiles) and recursive-
    # descent Makefiles (LIST=... + include recurse.mk) get 'clean' from the
    # file that includes them.
    has_rule = bool(re.search(r"^[A-Za-z0-9_%.$(][^#:]*:(?!=)",
                              body, re.MULTILINE))
    delegates = ("recurse.mk" in body
                 or (not has_rule and "include" in body))
    is_makefile = os.path.basename(path) in (
        "Makefile", "makefile", "GNUmakefile")
    if (is_makefile and not CLEAN_TARGET_RE.search(body)
            and not delegates):
        add("MK009", 1, "No 'clean' target in this Makefile.")

    if is_common:
        usefile = USEFILE_RE.search(body)
        if usefile:
            value = usefile.group(1).strip()
            # An empty USEFILE (USEFILE= with nothing after it) is valid:
            # it means the project has no .use file.
            if value:
                common_dir = os.path.dirname(os.path.abspath(path))
                # In the QNX recursive makefile system, $(PROJECT_ROOT) is
                # the directory holding common.mk and $(NAME) is that
                # directory's basename (e.g. apps/hello/common.mk with
                # NAME=hello).
                substituted = value.replace(
                    "$(NAME)", os.path.basename(common_dir))
                # Other variables ($(SECTION), $(PROJECT), ...) cannot be
                # resolved statically; qnx-doctor does not guess at them.
                if "$(" in substituted.replace("$(PROJECT_ROOT)", ""):
                    pass
                else:
                    substituted = substituted.replace(
                        "$(PROJECT_ROOT)", common_dir)
                    if os.path.isabs(substituted):
                        found = (substituted
                                 if os.path.isfile(substituted) else None)
                    else:
                        direct = os.path.join(common_dir, substituted)
                        if os.path.isfile(direct):
                            found = direct
                        else:
                            found = _resolve_in_variant_dirs(
                                common_dir, substituted)
                    if found is None:
                        add("MK011", _line_of(body, usefile.start()),
                            f"USEFILE source '{value}' does not exist next "
                            "to common.mk.")

    return findings


def _resolve_in_variant_dirs(common_dir: str, value: str) -> str | None:
    """Resolve a USEFILE path against the variant build directories.

    In the QNX recursive makefile system the build runs in a variant
    directory (app/<arch>/o/), so a USEFILE such as '../../../sync.c' is
    relative to that directory, not to common.mk's directory. Try every
    subdirectory (up to 3 levels deep) that holds a Makefile as the base.
    """
    for dirpath, dirnames, filenames in os.walk(common_dir):
        depth = dirpath[len(common_dir):].count(os.sep)
        if depth > 3:
            dirnames[:] = []
            continue
        if "Makefile" in filenames or "makefile" in filenames:
            candidate = os.path.normpath(os.path.join(dirpath, value))
            if os.path.isfile(candidate):
                return candidate
    return None


def _line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1
