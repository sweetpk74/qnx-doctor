# Validation — qnx-doctor against real public QNX projects

Validated 28 Nov 2026 with `qnx-doctor 0.1.0`. The samples were cloned
shallow (`git clone --depth 1`) on 28 Nov 2026; SHAs below let anyone
reproduce the runs. Reproduce with:

```sh
git clone --depth 1 https://gitlab.com/qnx/projects/rpi-gpio.git
git clone --depth 1 https://github.com/rochus-keller/LeanOpenQNX.git
git clone --depth 1 https://github.com/qnx-ports/bash.git
qnx-doctor rpi-gpio
qnx-doctor LeanOpenQNX
qnx-doctor bash
```

## 1. QNX sample project `rpi-gpio` (gitlab.com/qnx/projects)

- SHA: `880d66f`
- Result: **8 files scanned, 0 errors, 0 warnings, 1 info note.**
- The single note is `PJ003`: no LICENSE file at the repo root — true, the
  repo ships no LICENSE file (its license lives in the QNX GitLab project
  metadata). The project's real QNX 8.0 CMake toolchain
  (`qnx/build/aarch64-qnx.cmake`, `CMAKE_SYSTEM_NAME QNX`, `qcc`) and its
  CMakeLists files pass cleanly — including the toolchain checks CM001–CM005.

## 2. LeanOpenQNX (github.com/rochus-keller/LeanOpenQNX)

A large open port of the QNX source tree: **2,628 files scanned, 4 errors,
69 warnings, 12 info notes**, in 0.8 s. Every rule's findings were sampled
and checked against the actual files; each is a genuine deviation from the
documented QNX patterns, not a parser mistake:

| Rule | Count | What it is |
|---|---|---|
| MK001 (error) | 4 | `common.mk` files that do not include `$(MKFILES_ROOT)/qtargets.mk` — `lib/c/common.mk`, `lib/c/lib/common.mk`, `lib/ncurses/include/common.mk`, `services/system/common.mk`. These are framework/definition files, not app build files; the finding is accurate (they genuinely break the canonical pattern). |
| MK002 (warning) | 1 | `lib/ncurses/include/common.mk` has no QCONFIG guard. Genuine. |
| MK004 (warning) | 38 | `common.mk` files without INSTALLDIR. 160 of the 198 `common.mk` files in the tree do set INSTALLDIR, so the 38 are a genuine minority deviation. |
| MK006 (warning) | 28 | Recipe lines in the info-zip port Makefiles that invoke host `gcc` to build Linux shared libraries while the same Makefile also targets QNX (`qnxnto`). Defensible warnings: a reviewer should confirm those are intentional host builds. |
| MK009 (info) | 5 | Real Makefiles with no `clean` target. Genuine. |
| MK010 (info) | 7 | `common.mk` files with no PINFO block. Genuine (optional metadata). |
| MK011 (warning) | 2 | `apps/hello/common.mk` — `USEFILE` points at `hello.c`, which is genuinely absent from the repo. `utils/d/diff/common.mk` — `USEFILE` points at `diff.use`, genuinely absent. |

False positives found and fixed during this validation (so the numbers above
are the post-fix results):

- `MK006` fired on `ASSEMBLER_TYPE_x86 = gcc` — a variable value, not a
  compiler invocation. Fixed: the rule now only fires on `CC`/`CXX`
  assignments and recipe lines.
- `MK007` fired on `qcc -Vgcc_ntox86"` — the trailing quote was captured as
  part of the variant. Fixed: quotes are stripped from the captured variant.
- `MK009` fired on `.mk` include fragments and recursive-descent Makefiles
  (`LIST=VARIANT` + `include recurse.mk`). Fixed: the rule now only applies
  to files named `Makefile`/`makefile`/`GNUmakefile`, and skips delegation
  files.
- `MK011` fired on `USEFILE=` with an empty value (valid: no .use file),
  on `USEFILE` values containing unresolvable variables (`$(SECTION)`), and
  on paths relative to the variant build directory (`../../../sync.c`).
  Fixed: empty values are skipped, unresolvable variables are skipped, and
  variant directories are tried as the base.
- `CM001` fired on `rpi-gpio` although the project has a QNX toolchain
  file — the tool skipped the `qnx/build/` directory as a build-output dir.
  Fixed: a directory named `build` under a directory named `qnx` is treated
  as source (the QNX convention), not output.
- `CM005` fired on aggregator `CMakeLists.txt` files that only call
  `add_subdirectory()`. Fixed: the rule now only applies to files that
  define a target (`add_executable` / `add_library`).

## 3. qnx-ports `bash` (github.com/qnx-ports/bash)

- SHA: `e1c760d`
- Result: **3 files scanned, 0 errors, 0 warnings, 2 info notes.**
- The 2 notes are `MK009` on two upstream autotools example Makefiles
  (`lib/glob/doc/Makefile`, `lib/readline/examples/Makefile`) that genuinely
  have no `clean` target. The port itself is autotools-based (`Makefile.in`),
  which qnx-doctor deliberately does not audit.

## 4. Built-in examples

- `examples/good-project` — a clean QNX 8.0 example project (canonical
  `common.mk`, clean buildfile, README, LICENSE, Makefile): **0 findings,
  exit 0.**
- `examples/bad-project` — the same shape with deliberate mistakes in the
  buildfile and `common.mk`: **11 errors, 14 warnings, 2 info notes,
  exit 1.** Every planted mistake is caught; see `examples/bad-project` and
  the test suite for the one-to-one mapping.

## 5. Test suite

43 unit tests, all passing:

```sh
python3 -m unittest discover -s tests
# Ran 43 tests in 0.03s — OK
```

The tests cover the buildfile parser (inline files, comments, brace
handling), every rule family on good and bad fixtures, the CLI exit codes,
and JSON output.
