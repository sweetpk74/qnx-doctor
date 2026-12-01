"""mkifs buildfile parser and checks (rules BF001-BF022).

The grammar implemented here is the one in the QNX SDP 8.0 Utilities
Reference (mkifs) and the "Buildfile syntax" guide:

* A line is ``[attributes] file_specification``; either part is optional.
* ``#`` starts a comment, but only when there is a space before it, and
  only outside inline files.
* Attributes are boolean (``+name`` / ``-name``) or value (``name=value``),
  with no spaces around ``=``. Several attributes go inside ONE pair of
  brackets: ``[uid=0 gid=0] file``.
* An inline file is ``name = { ... }``; its contents are literal text.
* The boot section is ``[virtual=<cpu>,<format>] .bootstrap = { ... }`` and
  must invoke procnto; the startup script is ``[+script] .script = { ... }``.

The parser is a small line-based state machine: it tracks whether it is
inside an inline file (brace depth) so that ``#`` and ``[`` inside file
contents are not mistaken for buildfile syntax.
"""

from __future__ import annotations

import os
import re

from .findings import Finding
from .rules import DATA_VALUES, MKIFS_ATTRIBUTES, MKIFS_CPUS, RULES, TYPE_VALUES

# A line that opens an inline file: [optional attrs] name = {
# ([ \t]*, never \s*: \s matches newlines and would swallow the next line
# when a line ends with '='.)
INLINE_OPEN_RE = re.compile(
    r"^[ \t]*(?:\[[^\]]*\][ \t]*)?(?P<name>\S+)[ \t]*=[ \t]*\{[ \t]*$"
)
# A line that is only attribute groups and/or a filename.
ATTR_GROUP_RE = re.compile(r"\[[^\]]*\]")
# One attribute token inside [ ... ].
ATTR_TOKEN_RE = re.compile(r"^[+-]?[A-Za-z_][A-Za-z0-9_]*(=.*)?$")


class BuildfileEntry:
    """One parsed line of a buildfile (outside inline files)."""

    def __init__(self, lineno: int, raw: str, attrs: list, spec: str):
        self.lineno = lineno
        self.raw = raw
        self.attrs = attrs  # list of (token, attr_name, value_or_None)
        self.spec = spec    # file specification part (may be "")


def strip_comment(line: str) -> tuple[str, bool]:
    """Remove a buildfile comment. Returns (text, had_bad_hash).

    A '#' starts a comment only when preceded by a space (or at line
    start). A '#' glued to the previous word is part of the filename, and
    qnx-doctor flags it (BF014) because the docs require the space.
    """
    idx = line.find("#")
    if idx == -1:
        return line, False
    if idx == 0 or line[idx - 1] in (" ", "\t"):
        return line[:idx], False
    return line, True


def parse_attributes(text: str) -> list:
    """Parse the tokens inside one [ ... ] group.

    Returns a list of (token, name, value) where value is None for boolean
    attributes. Tokens that do not match the attribute grammar are returned
    with name=None so the caller can flag them.
    """
    out = []
    for token in text.split():
        if token.startswith(("+", "-")):
            name = token[1:]
            value = None
            if "=" in name:
                name, value = name.split("=", 1)
            out.append((token, name, value))
        elif "=" in token:
            name, value = token.split("=", 1)
            out.append((token, name, value))
        else:
            out.append((token, token, None))
    return out


def parse_buildfile(text: str) -> tuple[list, list]:
    """Parse buildfile text into entries and inline files.

    Returns (entries, inline_files). entries are BuildfileEntry objects for
    lines outside inline files. inline_files are dicts with keys:
    name, lineno (opening line), attrs (raw attribute text or ""), lines
    (the literal content lines), closed (bool).
    """
    entries: list[BuildfileEntry] = []
    inline_files: list[dict] = []
    current: dict | None = None
    depth = 0

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.rstrip("\n")

        if current is not None:
            # Inside an inline file: count braces (backslash-escaped
            # braces are literal content, not structure).
            content = line
            depth += _brace_delta(content)
            if depth <= 0:
                current["closed"] = True
                current = None
                depth = 0
            else:
                current["lines"].append(content)
            continue

        stripped, _ = strip_comment(line)
        if not stripped.strip():
            continue

        match = INLINE_OPEN_RE.match(stripped)
        if match:
            attr_match = ATTR_GROUP_RE.search(stripped)
            current = {
                "name": match.group("name"),
                "lineno": lineno,
                "attrs": attr_match.group(0) if attr_match else "",
                "lines": [],
                "closed": False,
            }
            inline_files.append(current)
            depth = 1
            continue

        groups = ATTR_GROUP_RE.findall(stripped)
        spec = ATTR_GROUP_RE.sub("", stripped).strip()
        attrs: list = []
        for group in groups:
            attrs.extend(parse_attributes(group[1:-1]))
        entries.append(BuildfileEntry(lineno, line, attrs, spec))

    if current is not None:
        current["closed"] = False
    return entries, inline_files


def _brace_delta(line: str) -> int:
    """Net brace change of one inline-file line, honouring backslash escapes."""
    delta = 0
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            delta += 1
        elif ch == "}":
            delta -= 1
        i += 1
    return delta


def _is_mkifs_buildfile(text: str) -> bool:
    """Heuristic: does this .build file look like a QNX mkifs buildfile?

    .build is also the extension of NAnt/Ant XML build files, which are not
    QNX buildfiles at all. A real mkifs buildfile has bracket attributes or
    the classic [virtual= / [+script] markers.
    """
    if text.lstrip().startswith("<?xml") or "<project" in text[:500]:
        return False
    markers = ("[virtual=", "[+script]", "[data=", "[type=link]",
               "[perms=", "[uid=", "[search=", "[+compress]")
    if any(marker in text for marker in markers):
        return True
    # Fallback: many lines shaped like "[...] filename".
    bracket_lines = sum(
        1 for line in text.splitlines()
        if line.strip().startswith("[") and "]" in line
    )
    return bracket_lines >= 3


def _attr_names(attrs: list) -> list:
    return [name for (_token, name, _value) in attrs]


def check_buildfile(path: str, text: str, *, root: str | None = None,
                    max_image_size_mb: int = 64) -> list[Finding]:
    """Run all BF rules over one buildfile. Returns findings."""
    findings: list[Finding] = []
    display = path

    def add(rule_id: str, lineno: int, message: str) -> None:
        rule = RULES[rule_id]
        findings.append(Finding(rule_id, rule.severity, display, lineno,
                                message, rule.suggestion))

    entries, inline_files = parse_buildfile(text)
    lines = text.splitlines()

    # -- structural checks over inline files ---------------------------
    boot_sections = [f for f in inline_files
                     if "virtual=" in f["attrs"]]
    script_sections = [f for f in inline_files
                       if "+script" in f["attrs"]]

    for inline in inline_files:
        if not inline["closed"]:
            add("BF009", inline["lineno"],
                f"Inline file '{inline['name']}' is opened with '{{' but never closed.")

    if not boot_sections:
        add("BF011", 1, "No [virtual=...] bootfile section in this buildfile.")
    else:
        for boot in boot_sections:
            body = "\n".join(boot["lines"])
            if "procnto" not in body:
                add("BF010", boot["lineno"],
                    "Boot section never invokes procnto; the image cannot boot.")
            if "+compress" not in boot["attrs"]:
                add("BF022", boot["lineno"],
                    "Boot section does not use +compress; the image is larger than it needs to be.")
            # BF015: unknown CPU in virtual=
            virtual = re.search(r"virtual=([^,\s\]]+)", boot["attrs"])
            if virtual and virtual.group(1) not in MKIFS_CPUS:
                add("BF015", boot["lineno"],
                    f"Unknown CPU '{virtual.group(1)}' in virtual=; known CPUs are "
                    f"{', '.join(sorted(MKIFS_CPUS))}.")

    if not script_sections:
        add("BF012", 1, "No [+script] startup script section in this buildfile.")
    else:
        for script in script_sections:
            if script["closed"] and not any(line.strip() for line in script["lines"]):
                add("BF013", script["lineno"],
                    "The [+script] section is empty; nothing runs at startup.")

    # -- per-line checks ---------------------------------------------------
    seen_targets: dict[str, int] = {}
    estimated_size = 0
    base_dir = os.path.dirname(os.path.abspath(path))

    for entry in entries:
        raw = entry.raw
        # Attribute groups and bracket balance are judged on the line with
        # its comment removed: brackets inside a comment are not syntax.
        stripped_line, _ = strip_comment(raw)
        # BF004: unbalanced brackets.
        if stripped_line.count("[") != stripped_line.count("]"):
            add("BF004", entry.lineno,
                "Unbalanced square brackets on this line.")
        # BF001: more than one attribute group on the line.
        groups = ATTR_GROUP_RE.findall(stripped_line)
        if len(groups) > 1:
            add("BF001", entry.lineno,
                "Attributes are split across several bracket groups; combine "
                "them into one, e.g. [uid=0 gid=0] file.")
        # BF014: '#' glued to the previous word.
        _, bad_hash = strip_comment(raw)
        if bad_hash:
            add("BF014", entry.lineno,
                "A '#' comment must be preceded by a space; here it is glued "
                "to the previous word and becomes part of the filename.")

        # BF003: spaces around '=' inside a bracket group. This must be
        # checked on the raw group text: tokens are split on whitespace, so
        # a token can never contain a space.
        for group in groups:
            if re.search(r"\s=|=\s", group[1:-1]):
                add("BF003", entry.lineno,
                    f"Attribute group '{group}' has spaces around '='; use "
                    "[attribute=value] with no spaces.")

        seen_names: set[str] = set()
        # A group that already failed BF003 (spaces around '=') is malformed
        # as a whole; its tokens are fragments of a broken assignment, so
        # token-level checks would only add noise. Skip them.
        broken_groups = {g for g in groups
                         if re.search(r"\s=|=\s", g[1:-1])}
        for group in groups:
            if group in broken_groups:
                continue
            for token, name, value in parse_attributes(group[1:-1]):
                _check_attribute_token(token, name, value, entry, add,
                                       seen_names, base_dir, root)
        # NOTE: entry.attrs is the flattened list used by the spec checks
        # below; it still contains every token (broken or not).
        entry.attrs = [a for g in groups
                       for a in parse_attributes(g[1:-1])]

        # File specification checks.
        spec = entry.spec
        if not spec:
            continue
        is_link = any(name == "type" and value == "link"
                      for (_t, name, value) in entry.attrs)
        if "=" in spec:
            target, source = spec.split("=", 1)
            target = target.strip()
            source = source.strip()
            if target:
                _check_target_duplicate(seen_targets, target, entry.lineno, add)
            # For [type=link] entries the source is a target-side path, not
            # a host file — never check it for existence on the host.
            # The same applies to sources under standard target-filesystem
            # roots (/dev, /proc, /bin, ...): those are paths inside the
            # image, not files on the host.
            if source and "/" in source and not is_link \
                    and not _is_target_path(source):
                resolved = _resolve(source, base_dir, root)
                if resolved is None:
                    add("BF019", entry.lineno,
                        f"Host file '{source}' referenced by this mapping "
                        "was not found.")
                else:
                    estimated_size += _safe_size(resolved)
        else:
            target = spec.strip()
            if is_link:
                add("BF008", entry.lineno,
                    "[type=link] entry has no target=source mapping.")
            if target:
                _check_target_duplicate(seen_targets, target, entry.lineno, add)
            resolved = _resolve(target, base_dir, root)
            if resolved is not None:
                estimated_size += _safe_size(resolved)

    # BF021: estimated image size.
    limit = max_image_size_mb * 1024 * 1024
    if estimated_size > limit:
        add("BF021", 1,
            f"Files referenced by this buildfile that exist on the host "
            f"already total {estimated_size / (1024 * 1024):.1f} MiB, over the "
            f"{max_image_size_mb} MiB budget.")

    return findings


def _check_attribute_token(token: str, name: str, value, entry, add,
                           seen_names: set, base_dir: str,
                           root: str | None) -> None:
    """Token-level attribute checks (BF002, BF005-BF007, BF016, BF018, BF020)."""
    if name is None or not ATTR_TOKEN_RE.match(token):
        add("BF002", entry.lineno,
            f"'{token}' is not a valid mkifs attribute.")
        return
    base = name.lstrip("+-")
    if base not in MKIFS_ATTRIBUTES:
        add("BF002", entry.lineno,
            f"Unknown mkifs attribute '{base}'. Known attributes: "
            f"{', '.join(sorted(MKIFS_ATTRIBUTES))}.")
        return
    if base in seen_names:
        add("BF007", entry.lineno,
            f"Attribute '{base}' appears twice in one bracket group.")
    seen_names.add(base)
    if base in ("uid", "gid") and value is not None and not value.isdigit():
        add("BF005", entry.lineno,
            f"{base}='{value}' is not numeric; use a numeric id.")
    if base == "perms" and value is not None and not _valid_perms(value):
        add("BF006", entry.lineno,
            f"perms='{value}' is not a valid permission spec "
            "(octal number, '*', or symbolic mode).")
    if base == "data" and value is not None and value not in DATA_VALUES:
        add("BF016", entry.lineno,
            f"Unrecognised data='{value}'; documented values are "
            "'c' and 'copy'.")
    if base == "type" and value is not None and value not in TYPE_VALUES:
        add("BF018", entry.lineno,
            f"Unrecognised type='{value}'; the documented file type "
            "is 'link'.")
    if base == "search" and value:
        for candidate in value.split(":"):
            if candidate and not _resolve(candidate, base_dir, root):
                add("BF020", entry.lineno,
                    f"search= directory '{candidate}' does not exist.")


def _is_target_path(source: str) -> bool:
    """True when a mapping source is a path inside the target image
    (/dev, /proc, /bin, ...) rather than a file on the host."""
    return any(
        source == prefix or source.startswith(prefix + "/")
        for prefix in ("/dev", "/proc", "/bin", "/sbin", "/usr", "/lib",
                       "/etc", "/tmp", "/var")
    )


def _check_target_duplicate(seen: dict, target: str, lineno: int, add) -> None:
    if target in seen:
        add("BF017", lineno,
            f"Target path '{target}' is listed twice (first at line "
            f"{seen[target]}); one entry silently replaces the other unless "
            "+dupignore marks the override.")
    else:
        seen[target] = lineno


def _valid_perms(value: str) -> bool:
    """perms is an octal number, '*', or a symbolic mode string."""
    if value == "*":
        return True
    if re.fullmatch(r"[0-7]{3,4}", value):
        return True
    if re.fullmatch(r"[ugoa]*[+-=][rwxXst]*", value):
        return True
    if re.fullmatch(r"[ugoa]*[+-=][rwxXst]*(,[ugoa]*[+-=][rwxXst]*)+", value):
        return True
    return False


def _resolve(candidate: str, base_dir: str, root: str | None) -> str | None:
    """Resolve a host path the way a buildfile would: relative to the
    buildfile's directory, then under --root, then as given."""
    for base in (base_dir, root, ""):
        if base is None:
            continue
        path = os.path.join(base, candidate) if base else candidate
        if os.path.isfile(path):
            return path
    return None


def _safe_size(path: str) -> int:
    try:
        return os.path.getsize(path)
    except OSError:
        return 0
