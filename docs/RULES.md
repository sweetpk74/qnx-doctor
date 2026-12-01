# qnx-doctor rule catalogue

Every rule is grounded in the QNX SDP 8.0 documentation (mkifs Utilities
Reference, Buildfile syntax guide, Programmer's Guide Makefile conventions)
or in the public QNX sample projects on gitlab.com/qnx and github.com/qnx-ports.
This file is generated from the rule registry in qnx_doctor/rules.py —
run the snippet at the bottom of this file to regenerate it.

## Buildfile (mkifs) — BF

### BF001 [error] — Multiple attribute groups on one line

Attributes on one line must be combined inside a single pair of square brackets, e.g. [uid=0 gid=0] file. Writing [uid=0] [gid=0] file is incorrect: mkifs applies only the first group as documented.

**Fix:** Combine all attributes into one bracket group: [uid=0 gid=0] file.

**Reference:** https://www.qnx.com/developers/docs/7.1/com.qnx.doc.neutrino.building/topic/buildfiles/buildfile_syntax.html

### BF002 [error] — Unknown mkifs attribute

The attribute name is not one mkifs recognises (SDP 8.0). A typo here is silently ignored by mkifs, so the intended effect never happens.

**Fix:** Fix the spelling or remove the attribute. See 'qnx-doctor --explain BF002' for the known list.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF003 [error] — Spaces around '=' in an attribute

Value attributes take the form [attribute=value] with no spaces around the equals sign. A space breaks the attribute into two tokens.

**Fix:** Remove the spaces: [uid=0], not [uid = 0].

**Reference:** https://www.qnx.com/developers/docs/7.1/com.qnx.doc.neutrino.building/topic/buildfiles/buildfile_syntax.html

### BF004 [error] — Unbalanced square brackets

A line opens a '[' attribute group but never closes it (or closes one that was never opened). mkifs cannot parse the line.

**Fix:** Close the bracket group on the same line.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF005 [error] — uid/gid is not numeric

uid and gid take a numeric id (e.g. uid=0). A name is not resolved by mkifs.

**Fix:** Use the numeric user/group id, e.g. [uid=0 gid=0].

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF006 [error] — Invalid perms value

perms takes an octal number (e.g. 0755), '*' (use the host file's permissions), or a symbolic mode string. Anything else is not a valid permission spec.

**Fix:** Use an octal mode such as perms=0755, or perms=*.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF007 [error] — Duplicate attribute in one bracket group

The same attribute appears twice in one bracket group, e.g. [uid=0 uid=1]. Only one value can win, so the line is ambiguous.

**Fix:** Keep one value per attribute in the group.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF008 [error] — [type=link] without a target=source mapping

A link entry must map a target path to a source, e.g. [type=link] /dev/console=/dev/ser1. Without '=', there is nothing to link to.

**Fix:** Write the mapping: [type=link] /dev/console=/dev/ser1.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF009 [error] — Unclosed inline file

An inline file opened with 'name = {' is never closed with a matching '}'. mkifs will consume the rest of the buildfile as file content.

**Fix:** Close the inline file with a '}' on its own line.

**Reference:** https://www.qnx.com/developers/docs/7.1/com.qnx.doc.neutrino.building/topic/buildfiles/buildfile_syntax.html

### BF010 [error] — Boot section starts no process manager

The [virtual=...] boot section's inline content never invokes procnto (or procnto-smp / procnto-instr). Without the process manager the image cannot boot.

**Fix:** Start procnto in the boot section, e.g. 'PATH=:/proc/boot procnto -v'.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF011 [warning] — No [virtual=...] bootfile section

The buildfile has no bootfile section, so mkifs produces an image with no boot entry. That is fine for a data-only image, but not for a bootable OS image.

**Fix:** Add a [virtual=<cpu>,<format>] .bootstrap = { ... } section, or confirm this image is intentionally not bootable.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF012 [warning] — No [+script] startup script section

The buildfile has no [+script] section, so nothing runs at startup after the process manager starts (no drivers, no shell, no app).

**Fix:** Add a [+script] .script = { ... } section with the startup commands.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF013 [warning] — Empty [+script] section

The [+script] section exists but contains no commands, so the system boots to an idle process manager.

**Fix:** Add startup commands to the script, or remove the empty section.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF014 [warning] — Comment '#' with no space before it

In a buildfile a '#' starts a comment only when there is a space between the buildfile command and the '#'. Without the space the '#' is part of the filename.

**Fix:** Put a space before '#': 'file # comment', not 'file# comment'.

**Reference:** https://www.qnx.com/developers/docs/7.1/com.qnx.doc.neutrino.building/topic/buildfiles/buildfile_syntax.html

### BF015 [warning] — Unknown CPU in virtual=

The CPU name in [virtual=<cpu>,...] is not one of the CPUs mkifs knows (x86, x86_64, armle, armle-v7, aarch64le, ppcbe, ...). The image may be built for the wrong processor.

**Fix:** Use a documented CPU name, e.g. [virtual=x86_64,elf] or [virtual=aarch64le,elf].

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF016 [warning] — Unrecognised data= value

The data attribute takes a uip spec; the documented values in the QNX examples are 'c' and 'copy'. An unknown value is likely a typo.

**Fix:** Use [data=c] or [data=copy].

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF017 [warning] — Duplicate target path in the image

The same target path is listed twice. mkifs resolves this with the +dupignore attribute: the earlier entry wins unless the later one carries +dupignore (or vice versa). An unintentional duplicate means one file silently replaces the other.

**Fix:** Remove the duplicate, or mark the intentional override with [+dupignore].

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF018 [warning] — Unrecognised type= value

The type attribute's documented file type in the QNX examples is 'link'. An unknown type is likely a typo and may not do what was intended.

**Fix:** Use [type=link] for links, or drop the type attribute.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF019 [warning] — Referenced host file not found

A 'target=hostpath' mapping points at a host file that does not exist next to the buildfile (or under --root). mkifs resolves bare names via MKIFS_PATH, but an explicit path that is missing will break the build.

**Fix:** Fix the path, or place the file where the buildfile expects it.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF020 [warning] — search= directory does not exist

A [search=...] path does not exist on the host, so files under it will not be found by mkifs.

**Fix:** Fix the search path or create the directory.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF021 [info] — Estimated image size is large

The files referenced by the buildfile that exist on the host already add up to more than the size budget (default 64 MiB). Large images may not fit the target's flash or RAM.

**Fix:** Drop unneeded files, use [+compress], or raise the budget with --max-image-size.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

### BF022 [info] — Bootfile without +compress

The [virtual=...] boot section does not use +compress. Compressing the boot image is the usual way to shrink it.

**Fix:** Consider [virtual=<cpu>,<format> +compress].

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/m/mkifs.html

## Makefile / common.mk — MK

### MK001 [error] — common.mk does not include qtargets.mk

The last line of a common.mk must be 'include $(MKFILES_ROOT)/qtargets.mk'. That include is what figures out which CPU compiler to use and what binary to make. Without it, the QNX recursive makefile system does nothing.

**Fix:** End common.mk with: include $(MKFILES_ROOT)/qtargets.mk

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

### MK002 [warning] — common.mk missing the QCONFIG guard

The canonical common.mk starts with the QCONFIG guard (ifndef QCONFIG / QCONFIG=qconfig.mk / endif) and then 'include $(QCONFIG)'. Without it, a site-specific qconfig.mk cannot be honoured.

**Fix:** Start common.mk with the four-line QCONFIG guard, then include $(QCONFIG).

**Reference:** https://www.qnx.com/developers/docs/7.1/com.qnx.doc.neutrino.prog/topic/make_convent_qconfig.mk.html

### MK003 [warning] — C++ flags in CCFLAGS

In QNX SDP 7.1 and later, CCFLAGS is passed to the C compiler only; C++ flags belong in CXXFLAGS. C++-only flags in CCFLAGS are silently ignored for C++ files (or break the C compile).

**Fix:** Move C++ flags (e.g. -std=c++, -stdlib=) to CXXFLAGS.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

### MK004 [warning] — INSTALLDIR not set in common.mk

INSTALLDIR tells the makefile system where to install the built binary (e.g. usr/bin). Without it, 'make install' has no defined destination.

**Fix:** Set INSTALLDIR, e.g. INSTALLDIR=usr/bin.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

### MK005 [warning] — Hardcoded absolute SDP path

The makefile hardcodes an absolute path to an SDP installation (e.g. /opt/qnx800). That path does not exist on another developer's or the CI machine's host, so the build is not portable.

**Fix:** Use $(QNX_TARGET) and $(QNX_HOST) instead of absolute SDP paths.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

### MK006 [warning] — Native compiler used instead of qcc

The makefile invokes gcc/g++/clang directly while the project targets QNX. The QNX compiler driver is qcc, which sets up the QNX include and library paths; a bare gcc builds for the host, not the target.

**Fix:** Use qcc (e.g. CC = qcc -Vgcc_ntoaarch64le) for QNX targets.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

### MK007 [warning] — Unknown qcc -V variant

The qcc -V argument is not a known QNX target variant (e.g. gcc_ntoaarch64le, gcc_ntox86_64, gcc_ntoarmv7le). An unknown variant fails the build.

**Fix:** Use a documented variant, e.g. qcc -Vgcc_ntoaarch64le.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

### MK008 [warning] — qconfig.mk included without the QCONFIG guard

include $(QCONFIG) appears without the 'ifndef QCONFIG' guard, so a site override of QCONFIG cannot take effect.

**Fix:** Wrap the include in the QCONFIG guard.

**Reference:** https://www.qnx.com/developers/docs/7.1/com.qnx.doc.neutrino.prog/topic/make_convent_qconfig.mk.html

### MK009 [info] — No clean target in Makefile

The Makefile has no 'clean' target, so stale objects cannot be removed without deleting them by hand.

**Fix:** Add a 'clean:' target that removes built objects and binaries.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

### MK010 [info] — No PINFO block in common.mk

A PINFO block (define PINFO / PINFO DESCRIPTION=... / endef) gives the built package a description. It is optional but standard in QNX projects.

**Fix:** Add a PINFO block with a one-line DESCRIPTION.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

### MK011 [warning] — USEFILE source file not found

USEFILE names a source file that does not exist next to common.mk, so the build will fail when it tries to compile it.

**Fix:** Fix the USEFILE path or add the missing source file.

**Reference:** https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.prog/topic/make_convent_Single_application.html

## CMake / QNX toolchain — CM

### CM001 [warning] — QNX CMake project without a QNX toolchain file

The CMakeLists mentions QNX, but the project has no QNX toolchain file (*-qnx.cmake) and does not set CMAKE_SYSTEM_NAME to QNX. Without a toolchain, CMake configures a host build, not a QNX target build.

**Fix:** Add a QNX toolchain file (setting CMAKE_SYSTEM_NAME QNX, qcc as the compiler) and pass -DCMAKE_TOOLCHAIN_FILE=<file>.

**Reference:** https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/qnx/build/aarch64-qnx.cmake

### CM002 [warning] — Toolchain sets CMAKE_SYSTEM_NAME to something other than QNX

A toolchain file that claims to be for QNX sets CMAKE_SYSTEM_NAME to a different system, so the build targets the wrong OS.

**Fix:** Set CMAKE_SYSTEM_NAME to QNX in the toolchain file.

**Reference:** https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/qnx/build/aarch64-qnx.cmake

### CM003 [warning] — Toolchain does not set CMAKE_SYSTEM_VERSION

A QNX toolchain file should set CMAKE_SYSTEM_VERSION (800 for QNX SDP 8.0) so the build records which QNX release it targets.

**Fix:** Set CMAKE_SYSTEM_VERSION to 800 in the toolchain file.

**Reference:** https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/qnx/build/aarch64-qnx.cmake

### CM004 [warning] — Toolchain uses a host compiler instead of qcc

The QNX toolchain file sets the C/C++ compiler to something other than qcc/QCC. The QNX compiler driver is qcc; a host compiler builds for the wrong target.

**Fix:** Set CMAKE_C_COMPILER to qcc and CMAKE_CXX_COMPILER to QCC (or the $QNX_HOST/usr/bin/qcc and q++ paths).

**Reference:** https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/qnx/build/aarch64-qnx.cmake

### CM005 [info] — No install() rules in CMakeLists.txt

The CMakeLists builds targets but never installs them, so the built binaries are not staged for the OS image.

**Fix:** Add install(TARGETS ... DESTINATION ...) rules.

**Reference:** https://gitlab.com/qnx/projects/rpi-gpio/-/blob/main/resmgr/CMakeLists.txt

## Project-wide — PJ

### PJ001 [error] — QNX claim in README is not backed by QNX artifacts

The README claims the project targets QNX, but no QNX artifacts were found anywhere in the tree: no buildfile, no common.mk/qtargets.mk, no qcc/QNX_TARGET/mkifs reference, and no QNX CMake toolchain. A project that only names QNX in its README does not genuinely target QNX.

**Fix:** Add real QNX build artifacts (a buildfile, a QNX Makefile, or a QNX CMake toolchain), or remove the QNX claim from the README.

**Reference:** https://qnx.devpost.com/rules

### PJ002 [warning] — Buildfile present but nothing builds the binaries it needs

The project has mkifs buildfile(s) but no Makefile or CMakeLists.txt anywhere, so there is no build step that produces the binaries the image lists.

**Fix:** Add a Makefile or CMakeLists.txt that builds the binaries referenced by the buildfile.

**Reference:** https://qnx.devpost.com/rules

### PJ003 [info] — No LICENSE file

The project has no LICENSE file, so its open-source license is not detectable. The hackathon requires a detectable open-source license.

**Fix:** Add a LICENSE file (e.g. MIT) at the project root.

**Reference:** https://qnx.devpost.com/rules

### PJ004 [info] — No README file

The project has no README, so a reviewer cannot tell what it is or how to build it.

**Fix:** Add a README.md with a description and build/run instructions.

**Reference:** https://qnx.devpost.com/rules

## Known mkifs attributes

autolink, bigendian, cd, chain, code, compress, data, dperms, drop, dupignore, filter, followlink, gid, image, keeplinked, keepsection, linker, module, optional, page_align, pagesizes, perms, physical, prefix, ram, raw, script, search, type, uid, virtual
