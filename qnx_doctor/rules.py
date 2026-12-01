"""Rule catalogue for qnx-doctor.

Every rule is grounded in the QNX SDP 8.0 documentation (mkifs Utilities
Reference, Buildfile syntax guide, Programmer's Guide Makefile conventions)
or in the public QNX sample projects on gitlab.com/qnx and github.com/qnx-ports.
"""

from __future__ import annotations

from .findings import Rule

MKIFS_DOC = "https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html"
BUILDFILE_DOC = "https://www.qnx.com/developers/docs/7.1/com.qnx.doc.neutrino.building/topic/buildfiles/buildfile_syntax.html"
MAKE_DOC = "https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html"
QCONFIG_DOC = "https://www.qnx.com/developers/docs/7.1/com.qnx.doc.neutrino.prog/topic/make_convent_qconfig.mk.html"

RULES: dict[str, Rule] = {}


def _register(rule: Rule) -> Rule:
    RULES[rule.id] = rule
    return rule


# ---------------------------------------------------------------- buildfile --
_register(Rule(
    "BF001", "error",
    "Multiple attribute groups on one line",
    "Attributes on one line must be combined inside a single pair of square "
    "brackets, e.g. [uid=0 gid=0] file. Writing [uid=0] [gid=0] file is "
    "incorrect: mkifs applies only the first group as documented.",
    "Combine all attributes into one bracket group: [uid=0 gid=0] file.",
    BUILDFILE_DOC,
))
_register(Rule(
    "BF002", "error",
    "Unknown mkifs attribute",
    "The attribute name is not one mkifs recognises (SDP 8.0). A typo here "
    "is silently ignored by mkifs, so the intended effect never happens.",
    "Fix the spelling or remove the attribute. See 'qnx-doctor --explain BF002' for the known list.",
    MKIFS_DOC,
))
_register(Rule(
    "BF003", "error",
    "Spaces around '=' in an attribute",
    "Value attributes take the form [attribute=value] with no spaces around "
    "the equals sign. A space breaks the attribute into two tokens.",
    "Remove the spaces: [uid=0], not [uid = 0].",
    BUILDFILE_DOC,
))
_register(Rule(
    "BF004", "error",
    "Unbalanced square brackets",
    "A line opens a '[' attribute group but never closes it (or closes one "
    "that was never opened). mkifs cannot parse the line.",
    "Close the bracket group on the same line.",
    MKIFS_DOC,
))
_register(Rule(
    "BF005", "error",
    "uid/gid is not numeric",
    "uid and gid take a numeric id (e.g. uid=0). A name is not resolved by "
    "mkifs.",
    "Use the numeric user/group id, e.g. [uid=0 gid=0].",
    MKIFS_DOC,
))
_register(Rule(
    "BF006", "error",
    "Invalid perms value",
    "perms takes an octal number (e.g. 0755), '*' (use the host file's "
    "permissions), or a symbolic mode string. Anything else is not a valid "
    "permission spec.",
    "Use an octal mode such as perms=0755, or perms=*.",
    MKIFS_DOC,
))
_register(Rule(
    "BF007", "error",
    "Duplicate attribute in one bracket group",
    "The same attribute appears twice in one bracket group, e.g. "
    "[uid=0 uid=1]. Only one value can win, so the line is ambiguous.",
    "Keep one value per attribute in the group.",
    MKIFS_DOC,
))
_register(Rule(
    "BF008", "error",
    "[type=link] without a target=source mapping",
    "A link entry must map a target path to a source, e.g. "
    "[type=link] /dev/console=/dev/ser1. Without '=', there is nothing to "
    "link to.",
    "Write the mapping: [type=link] /dev/console=/dev/ser1.",
    MKIFS_DOC,
))
_register(Rule(
    "BF009", "error",
    "Unclosed inline file",
    "An inline file opened with 'name = {' is never closed with a matching "
    "'}'. mkifs will consume the rest of the buildfile as file content.",
    "Close the inline file with a '}' on its own line.",
    BUILDFILE_DOC,
))
_register(Rule(
    "BF010", "error",
    "Boot section starts no process manager",
    "The [virtual=...] boot section's inline content never invokes procnto "
    "(or procnto-smp / procnto-instr). Without the process manager the image "
    "cannot boot.",
    "Start procnto in the boot section, e.g. 'PATH=:/proc/boot procnto -v'.",
    MKIFS_DOC,
))
_register(Rule(
    "BF011", "warning",
    "No [virtual=...] bootfile section",
    "The buildfile has no bootfile section, so mkifs produces an image with "
    "no boot entry. That is fine for a data-only image, but not for a "
    "bootable OS image.",
    "Add a [virtual=<cpu>,<format>] .bootstrap = { ... } section, or confirm "
    "this image is intentionally not bootable.",
    MKIFS_DOC,
))
_register(Rule(
    "BF012", "warning",
    "No [+script] startup script section",
    "The buildfile has no [+script] section, so nothing runs at startup "
    "after the process manager starts (no drivers, no shell, no app).",
    "Add a [+script] .script = { ... } section with the startup commands.",
    MKIFS_DOC,
))
_register(Rule(
    "BF013", "warning",
    "Empty [+script] section",
    "The [+script] section exists but contains no commands, so the system "
    "boots to an idle process manager.",
    "Add startup commands to the script, or remove the empty section.",
    MKIFS_DOC,
))
_register(Rule(
    "BF014", "warning",
    "Comment '#' with no space before it",
    "In a buildfile a '#' starts a comment only when there is a space "
    "between the buildfile command and the '#'. Without the space the '#' is "
    "part of the filename.",
    "Put a space before '#': 'file # comment', not 'file# comment'.",
    BUILDFILE_DOC,
))
_register(Rule(
    "BF015", "warning",
    "Unknown CPU in virtual=",
    "The CPU name in [virtual=<cpu>,...] is not one of the CPUs mkifs knows "
    "(x86, x86_64, armle, armle-v7, aarch64le, ppcbe, ...). The image may be "
    "built for the wrong processor.",
    "Use a documented CPU name, e.g. [virtual=x86_64,elf] or "
    "[virtual=aarch64le,elf].",
    MKIFS_DOC,
))
_register(Rule(
    "BF016", "warning",
    "Unrecognised data= value",
    "The data attribute takes a uip spec; the documented values in the QNX "
    "examples are 'c' and 'copy'. An unknown value is likely a typo.",
    "Use [data=c] or [data=copy].",
    MKIFS_DOC,
))
_register(Rule(
    "BF017", "warning",
    "Duplicate target path in the image",
    "The same target path is listed twice. mkifs resolves this with the "
    "+dupignore attribute: the earlier entry wins unless the later one "
    "carries +dupignore (or vice versa). An unintentional duplicate means "
    "one file silently replaces the other.",
    "Remove the duplicate, or mark the intentional override with [+dupignore].",
    MKIFS_DOC,
))
_register(Rule(
    "BF018", "warning",
    "Unrecognised type= value",
    "The type attribute's documented file type in the QNX examples is "
    "'link'. An unknown type is likely a typo and may not do what was "
    "intended.",
    "Use [type=link] for links, or drop the type attribute.",
    MKIFS_DOC,
))
_register(Rule(
    "BF019", "warning",
    "Referenced host file not found",
    "A 'target=hostpath' mapping points at a host file that does not exist "
    "next to the buildfile (or under --root). mkifs resolves bare names via "
    "MKIFS_PATH, but an explicit path that is missing will break the build.",
    "Fix the path, or place the file where the buildfile expects it.",
    MKIFS_DOC,
))
_register(Rule(
    "BF020", "warning",
    "search= directory does not exist",
    "A [search=...] path does not exist on the host, so files under it will "
    "not be found by mkifs.",
    "Fix the search path or create the directory.",
    MKIFS_DOC,
))
_register(Rule(
    "BF021", "info",
    "Estimated image size is large",
    "The files referenced by the buildfile that exist on the host already "
    "add up to more than the size budget (default 64 MiB). Large images may "
    "not fit the target's flash or RAM.",
    "Drop unneeded files, use [+compress], or raise the budget with "
    "--max-image-size.",
    MKIFS_DOC,
))
_register(Rule(
    "BF022", "info",
    "Bootfile without +compress",
    "The [virtual=...] boot section does not use +compress. Compressing the "
    "boot image is the usual way to shrink it.",
    "Consider [virtual=<cpu>,<format> +compress].",
    MKIFS_DOC,
))

# ---------------------------------------------------------------- Makefile ---
_register(Rule(
    "MK001", "error",
    "common.mk does not include qtargets.mk",
    "The last line of a common.mk must be 'include $(MKFILES_ROOT)/qtargets.mk'. "
    "That include is what figures out which CPU compiler to use and what "
    "binary to make. Without it, the QNX recursive makefile system does "
    "nothing.",
    "End common.mk with: include $(MKFILES_ROOT)/qtargets.mk",
    MAKE_DOC,
))
_register(Rule(
    "MK002", "warning",
    "common.mk missing the QCONFIG guard",
    "The canonical common.mk starts with the QCONFIG guard (ifndef QCONFIG / "
    "QCONFIG=qconfig.mk / endif) and then 'include $(QCONFIG)'. Without it, "
    "a site-specific qconfig.mk cannot be honoured.",
    "Start common.mk with the four-line QCONFIG guard, then include $(QCONFIG).",
    QCONFIG_DOC,
))
_register(Rule(
    "MK003", "warning",
    "C++ flags in CCFLAGS",
    "In QNX SDP 7.1 and later, CCFLAGS is passed to the C compiler only; "
    "C++ flags belong in CXXFLAGS. C++-only flags in CCFLAGS are silently "
    "ignored for C++ files (or break the C compile).",
    "Move C++ flags (e.g. -std=c++, -stdlib=) to CXXFLAGS.",
    MAKE_DOC,
))
_register(Rule(
    "MK004", "warning",
    "INSTALLDIR not set in common.mk",
    "INSTALLDIR tells the makefile system where to install the built binary "
    "(e.g. usr/bin). Without it, 'make install' has no defined destination.",
    "Set INSTALLDIR, e.g. INSTALLDIR=usr/bin.",
    MAKE_DOC,
))
_register(Rule(
    "MK005", "warning",
    "Hardcoded absolute SDP path",
    "The makefile hardcodes an absolute path to an SDP installation "
    "(e.g. /opt/qnx800). That path does not exist on another developer's or "
    "the CI machine's host, so the build is not portable.",
    "Use $(QNX_TARGET) and $(QNX_HOST) instead of absolute SDP paths.",
    MAKE_DOC,
))
_register(Rule(
    "MK006", "warning",
    "Native compiler used instead of qcc",
    "The makefile invokes gcc/g++/clang directly while the project targets "
    "QNX. The QNX compiler driver is qcc, which sets up the QNX include and "
    "library paths; a bare gcc builds for the host, not the target.",
    "Use qcc (e.g. CC = qcc -Vgcc_ntoaarch64le) for QNX targets.",
    "https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html",
))
_register(Rule(
    "MK007", "warning",
    "Unknown qcc -V variant",
    "The qcc -V argument is not a known QNX target variant (e.g. "
    "gcc_ntoaarch64le, gcc_ntox86_64, gcc_ntoarmv7le). An unknown variant "
    "fails the build.",
    "Use a documented variant, e.g. qcc -Vgcc_ntoaarch64le.",
    "https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html",
))
_register(Rule(
    "MK008", "warning",
    "qconfig.mk included without the QCONFIG guard",
    "include $(QCONFIG) appears without the 'ifndef QCONFIG' guard, so a "
    "site override of QCONFIG cannot take effect.",
    "Wrap the include in the QCONFIG guard.",
    QCONFIG_DOC,
))
_register(Rule(
    "MK009", "info",
    "No clean target in Makefile",
    "The Makefile has no 'clean' target, so stale objects cannot be removed "
    "without deleting them by hand.",
    "Add a 'clean:' target that removes built objects and binaries.",
    MAKE_DOC,
))
_register(Rule(
    "MK010", "info",
    "No PINFO block in common.mk",
    "A PINFO block (define PINFO / PINFO DESCRIPTION=... / endef) gives the "
    "built package a description. It is optional but standard in QNX "
    "projects.",
    "Add a PINFO block with a one-line DESCRIPTION.",
    MAKE_DOC,
))
_register(Rule(
    "MK011", "warning",
    "USEFILE source file not found",
    "USEFILE names a source file that does not exist next to common.mk, so "
    "the build will fail when it tries to compile it.",
    "Fix the USEFILE path or add the missing source file.",
    MAKE_DOC,
))

# -------------------------------------------------------------------- CMake ---
_register(Rule(
    "CM001", "warning",
    "QNX CMake project without a QNX toolchain file",
    "The CMakeLists mentions QNX, but the project has no QNX toolchain file "
    "(*-qnx.cmake) and does not set CMAKE_SYSTEM_NAME to QNX. Without a "
    "toolchain, CMake configures a host build, not a QNX target build.",
    "Add a QNX toolchain file (setting CMAKE_SYSTEM_NAME QNX, qcc as the "
    "compiler) and pass -DCMAKE_TOOLCHAIN_FILE=<file>.",
    "https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/qnx/build/aarch64-qnx.cmake",
))
_register(Rule(
    "CM002", "warning",
    "Toolchain sets CMAKE_SYSTEM_NAME to something other than QNX",
    "A toolchain file that claims to be for QNX sets CMAKE_SYSTEM_NAME to a "
    "different system, so the build targets the wrong OS.",
    "Set CMAKE_SYSTEM_NAME to QNX in the toolchain file.",
    "https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/qnx/build/aarch64-qnx.cmake",
))
_register(Rule(
    "CM003", "warning",
    "Toolchain does not set CMAKE_SYSTEM_VERSION",
    "A QNX toolchain file should set CMAKE_SYSTEM_VERSION (800 for QNX SDP "
    "8.0) so the build records which QNX release it targets.",
    "Set CMAKE_SYSTEM_VERSION to 800 in the toolchain file.",
    "https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/qnx/build/aarch64-qnx.cmake",
))
_register(Rule(
    "CM004", "warning",
    "Toolchain uses a host compiler instead of qcc",
    "The QNX toolchain file sets the C/C++ compiler to something other than "
    "qcc/QCC. The QNX compiler driver is qcc; a host compiler builds for the "
    "wrong target.",
    "Set CMAKE_C_COMPILER to qcc and CMAKE_CXX_COMPILER to QCC (or the "
    "$QNX_HOST/usr/bin/qcc and q++ paths).",
    "https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/qnx/build/aarch64-qnx.cmake",
))
_register(Rule(
    "CM005", "info",
    "No install() rules in CMakeLists.txt",
    "The CMakeLists builds targets but never installs them, so the built "
    "binaries are not staged for the OS image.",
    "Add install(TARGETS ... DESTINATION ...) rules.",
    "https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/resmgr/CMakeLists.txt",
))

# ------------------------------------------------------------------ project --
_register(Rule(
    "PJ001", "error",
    "QNX claim in README is not backed by QNX artifacts",
    "The README claims the project targets QNX, but no QNX artifacts were "
    "found anywhere in the tree: no buildfile, no common.mk/qtargets.mk, no "
    "qcc/QNX_TARGET/mkifs reference, and no QNX CMake toolchain. A project "
    "that only names QNX in its README does not genuinely target QNX.",
    "Add real QNX build artifacts (a buildfile, a QNX Makefile, or a QNX "
    "CMake toolchain), or remove the QNX claim from the README.",
    "https://qnx.devpost.com/rules",
))
_register(Rule(
    "PJ002", "warning",
    "Buildfile present but nothing builds the binaries it needs",
    "The project has mkifs buildfile(s) but no Makefile or CMakeLists.txt "
    "anywhere, so there is no build step that produces the binaries the "
    "image lists.",
    "Add a Makefile or CMakeLists.txt that builds the binaries referenced "
    "by the buildfile.",
    "https://qnx.devpost.com/rules",
))
_register(Rule(
    "PJ003", "info",
    "No LICENSE file",
    "The project has no LICENSE file, so its open-source license is not "
    "detectable. The hackathon requires a detectable open-source license.",
    "Add a LICENSE file (e.g. MIT) at the project root.",
    "https://qnx.devpost.com/rules",
))
_register(Rule(
    "PJ004", "info",
    "No README file",
    "The project has no README, so a reviewer cannot tell what it is or how "
    "to build it.",
    "Add a README.md with a description and build/run instructions.",
    "https://qnx.devpost.com/rules",
))

#: The mkifs attribute names qnx-doctor knows (SDP 8.0 Utilities Reference).
MKIFS_ATTRIBUTES = {
    # boolean attributes (+attr / -attr)
    "autolink", "bigendian", "compress", "followlink", "keeplinked",
    "optional", "raw", "script", "dupignore", "page_align",
    # value attributes (attr=value)
    "cd", "chain", "code", "data", "dperms", "drop", "filter", "gid",
    "image", "linker", "module", "perms", "physical", "prefix", "ram",
    "search", "type", "uid", "virtual", "keepsection", "pagesizes",
}

#: CPU names mkifs accepts in [virtual=<cpu>,...].
MKIFS_CPUS = {
    "x86", "x86_64", "armle", "armle-v7", "armv7", "armbe",
    "aarch64le", "aarch64", "ppcbe", "ppcle", "mipsle", "mipsbe", "shle",
}

#: Values the data= attribute takes in the QNX documentation examples.
DATA_VALUES = {"c", "copy"}

#: Values the type= attribute takes in the QNX documentation examples.
TYPE_VALUES = {"link"}

#: qcc -V target variants (gcc/clang, QNX 8.0).
QCC_VARIANTS = {
    "gcc_ntoaarch64le", "gcc_ntox86_64", "gcc_ntoarmv7le", "gcc_ntox86",
    "gcc_ntoarmv7", "gcc_ntoaarch64",
    "clang_ntoaarch64le", "clang_ntox86_64", "clang_ntoarmv7le",
    "clang_ntox86", "clang_ntoarmv7", "clang_ntoaarch64",
}


def known_attribute_names() -> str:
    """Human-readable list of known mkifs attributes, for --explain output."""
    return ", ".join(sorted(MKIFS_ATTRIBUTES))
