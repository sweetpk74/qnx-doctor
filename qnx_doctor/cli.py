"""qnx-doctor command line interface.

Usage:
    qnx-doctor [options] [path ...]

Scans QNX project files (mkifs buildfiles, common.mk / Makefiles,
CMakeLists.txt / toolchain files) and reports mistakes with clear,
actionable messages. With no path it scans the current directory.

Exit codes:
    0  clean, or findings below the --fail-on threshold
    1  findings at or above the --fail-on threshold
    2  usage error (bad arguments, unreadable path)
"""

from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .buildfile import _is_mkifs_buildfile, check_buildfile
from .cmake import check_cmakelists, check_toolchain
from .findings import SEVERITY_RANK, ScanResult
from .makefile import check_makefile
from .project import check_project
from .report import render_json, render_text
from .rules import RULES, known_attribute_names

SKIP_DIRS = {".git", ".svn", "__pycache__", ".tox", "node_modules",
             ".venv", "venv", "build", "out"}
TEXT_EXTENSIONS = {
    ".build", ".bld", ".mk", ".cmake", ".txt", ".md", ".yml", ".yaml",
}


def _is_text_file(path: str) -> bool:
    """Best-effort check that a file is text (for project-wide scanning)."""
    try:
        with open(path, "rb") as handle:
            chunk = handle.read(4096)
        return b"\x00" not in chunk
    except OSError:
        return False


def _classify(path: str, text: str) -> str:
    """Return the checker kind for a file: buildfile, makefile, cmake,
    toolchain, or '' (not a QNX file)."""
    name = os.path.basename(path)
    if name in ("Makefile", "makefile", "GNUmakefile") or name.endswith(".mk"):
        return "makefile"
    if name == "CMakeLists.txt":
        return "cmake"
    if name.endswith(".cmake"):
        return "toolchain"
    if name.endswith((".build", ".bld")):
        return "buildfile" if _is_mkifs_buildfile(text) else ""
    return ""


SKIP_DIRS = {".git", ".svn", "__pycache__", ".tox", "node_modules",
             ".venv", "venv", "CMakeFiles"}
# Directories named "build" are build output — except QNX's own convention:
# QNX projects keep their toolchain and build configuration in qnx/build/,
# so a "build" directory whose parent is named "qnx" is source, not output.


def _iter_files(paths: list[str]) -> list[str]:
    """Expand paths (files or directories) into a sorted file list."""
    found: list[str] = []
    for path in paths:
        if os.path.isfile(path):
            found.append(path)
        elif os.path.isdir(path):
            for dirpath, dirnames, filenames in os.walk(path):
                kept = []
                for dirname in sorted(dirnames):
                    if dirname in SKIP_DIRS:
                        continue
                    if (dirname == "build"
                            and os.path.basename(dirpath) != "qnx"):
                        continue
                    kept.append(dirname)
                dirnames[:] = kept
                for filename in sorted(filenames):
                    found.append(os.path.join(dirpath, filename))
        else:
            raise FileNotFoundError(path)
    return sorted(set(found))


def _containing_root(path: str, roots: list[str]) -> str | None:
    """The input root a file belongs to (longest matching prefix)."""
    absolute = os.path.abspath(path)
    best: str | None = None
    for root in roots:
        if absolute == root or absolute.startswith(root + os.sep):
            if best is None or len(root) > len(best):
                best = root
    return best


def scan(paths: list[str], *, root: str | None = None,
         max_image_size_mb: int = 64,
         min_severity: str = "info") -> ScanResult:
    """Scan paths and return the result (findings filtered by severity)."""
    result = ScanResult()
    files = _iter_files(paths)

    # Project roots are the directories the user asked to scan (for a single
    # file input, the file's directory). Project-wide checks run once per
    # root, and a QNX toolchain file covers the CMakeLists under its root.
    input_roots: list[str] = []
    for path in paths:
        if os.path.isdir(path):
            input_roots.append(os.path.abspath(path))
        elif os.path.isfile(path):
            input_roots.append(os.path.dirname(os.path.abspath(path)))
    input_roots = sorted(set(input_roots))

    texts: dict[str, str] = {}
    candidates: list[tuple[str, str, str]] = []  # (path, kind, text)
    for path in files:
        if not _is_text_file(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError:
            continue
        absolute = os.path.abspath(path)
        kind = _classify(path, text)
        if kind:
            candidates.append((path, kind, text))
            texts[absolute] = text
        elif os.path.basename(path) in (
                "README.md", "README", "README.txt", "readme.md",
                "LICENSE", "LICENSE.md", "LICENSE.txt", "LICENCE",
                "COPYING", "UNLICENSE"):
            # README / LICENSE are needed for the project checks even though
            # no per-file checker looks at them.
            texts[absolute] = text

    # A QNX toolchain file covers the CMakeLists under its input root.
    toolchain_roots: set[str] = set()
    for path, kind, _text in candidates:
        if kind == "toolchain" and "qnx" in os.path.basename(path).lower():
            containing = _containing_root(path, input_roots)
            if containing:
                toolchain_roots.add(containing)

    # Run the checkers.
    for path, kind, text in candidates:
        rel = os.path.relpath(path)
        result.files_scanned.append(rel)
        if kind == "buildfile":
            result.findings.extend(
                check_buildfile(path, text, root=root,
                                max_image_size_mb=max_image_size_mb))
        elif kind == "makefile":
            result.findings.extend(check_makefile(path, text))
        elif kind == "cmake":
            containing = _containing_root(path, input_roots)
            result.findings.extend(
                check_cmakelists(path, text,
                                 containing in toolchain_roots))
        elif kind == "toolchain":
            result.findings.extend(check_toolchain(path, text))

    # Project-wide checks, once per input root. Only run them for roots that
    # actually contain QNX files or a README claiming QNX — otherwise every
    # directory would complain about a missing LICENSE/README.
    for project_root in input_roots:
        under_root = [p for p in texts if _containing_root(p, [project_root])]
        root_texts = {p: texts[p] for p in under_root}
        root_has_qnx_files = any(
            _containing_root(p, [project_root]) is not None
            for p, _k, _t in candidates
        )
        readme_claims = any(
            "qnx" in text.lower()
            for p, text in root_texts.items()
            if os.path.basename(p).lower().startswith("readme")
        )
        if root_has_qnx_files or readme_claims:
            result.findings.extend(
                check_project(project_root,
                              [os.path.relpath(p) for p in under_root],
                              {os.path.relpath(p): t
                               for p, t in root_texts.items()}))

    if min_severity != "info":
        threshold = SEVERITY_RANK[min_severity]
        result.findings = [f for f in result.findings
                           if SEVERITY_RANK[f.severity] >= threshold]
    return result


def _print_rules() -> None:
    print("qnx-doctor rules:\n")
    for rule in sorted(RULES.values(), key=lambda r: r.id):
        print(f"  {rule.id} [{rule.severity}] {rule.title}")
    print("\nUse 'qnx-doctor --explain <RULE>' for details.")


def _explain(rule_id: str) -> int:
    rule = RULES.get(rule_id.upper())
    if rule is None:
        print(f"qnx-doctor: unknown rule '{rule_id}'", file=sys.stderr)
        return 2
    print(f"{rule.id} [{rule.severity}] {rule.title}\n")
    print(rule.description)
    print(f"\nFix: {rule.suggestion}")
    if rule.reference:
        print(f"\nReference: {rule.reference}")
    if rule.id == "BF002":
        print(f"\nKnown mkifs attributes: {known_attribute_names()}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="qnx-doctor",
        description="Audit QNX 8.0 projects: mkifs buildfiles, common.mk / "
                    "Makefiles, and CMake toolchains. Flags mistakes with "
                    "clear, actionable messages.",
    )
    parser.add_argument("paths", nargs="*", default=["."],
                        help="files or directories to scan (default: .)")
    parser.add_argument("--format", choices=("text", "json"), default="text",
                        help="output format (default: text)")
    parser.add_argument("--severity", choices=("error", "warning", "info"),
                        default="info",
                        help="minimum severity to report (default: info)")
    parser.add_argument("--fail-on", choices=("error", "warning", "info",
                                              "never"), default="warning",
                        help="fail (exit 1) when findings at or above this "
                             "severity exist (default: warning)")
    parser.add_argument("--root", default=None,
                        help="directory to resolve buildfile host paths "
                             "against (in addition to the buildfile's own "
                             "directory)")
    parser.add_argument("--max-image-size", type=int, default=64, metavar="MB",
                        help="image-size budget in MiB for BF021 "
                             "(default: 64)")
    parser.add_argument("--rules", action="store_true",
                        help="list all rules and exit")
    parser.add_argument("--explain", metavar="RULE",
                        help="explain one rule in detail and exit")
    parser.add_argument("--version", action="version",
                        version=f"qnx-doctor {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.rules:
        _print_rules()
        return 0
    if args.explain:
        return _explain(args.explain)

    try:
        result = scan(
            args.paths,
            root=args.root,
            max_image_size_mb=args.max_image_size,
            min_severity=args.severity,
        )
    except FileNotFoundError as exc:
        print(f"qnx-doctor: no such file or directory: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(render_json(result))
    else:
        print(render_text(result))

    if args.fail_on == "never":
        return 0
    worst = result.worst_severity()
    if worst and SEVERITY_RANK[worst] >= SEVERITY_RANK[args.fail_on]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
