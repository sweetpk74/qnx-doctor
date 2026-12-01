# qnx-doctor — a QNX 8.0 project linter and buildfile auditor

`qnx-doctor` audits QNX projects on the host and flags mistakes with clear,
actionable messages — before you spend an hour wondering why `mkifs` produced
a broken image or why `make install` put your binary nowhere.

It checks:

- **mkifs buildfiles** (`.build` / `.bld`): unknown attributes, split attribute
  groups, bad permissions, duplicate target paths, a boot section that never
  starts `procnto`, missing startup script, unclosed inline files, unknown
  CPUs, missing host files, oversized images, and more (rules `BF001`–`BF022`).
- **QNX recursive makefiles** (`common.mk` / `Makefile`): missing
  `qtargets.mk`, missing QCONFIG guard, C++ flags in `CCFLAGS`, hardcoded SDP
  paths, native `gcc` instead of `qcc`, unknown `qcc -V` variants, missing
  `USEFILE` sources (rules `MK001`–`MK011`).
- **CMake QNX toolchains** (`CMakeLists.txt` / `*.cmake`): missing QNX
  toolchain file, wrong `CMAKE_SYSTEM_NAME` / version, host compiler instead
  of `qcc` (rules `CM001`–`CM005`).
- **The project as a whole**: a README that claims QNX with no QNX build
  artifacts behind it, a buildfile with nothing that builds its binaries, a
  missing LICENSE or README (rules `PJ001`–`PJ004`).

## Quick start

```sh
# No installation needed — pure Python 3.8+ standard library, no dependencies.
python3 -m qnx_doctor path/to/your-qnx-project

# Or install it:
pip install .
qnx-doctor path/to/your-qnx-project
```

Example output:

```text
examples/bad-project/bad.build
  :6 [ERROR] BF010: Boot section never invokes procnto; the image cannot boot.
      -> Start procnto in the boot section, e.g. 'PATH=:/proc/boot procnto -v'.
  :11 [ERROR] BF001: Attributes are split across several bracket groups; ...
```

Exit codes: `0` clean (or below the fail threshold), `1` findings at or
above `--fail-on`, `2` usage error. That makes it usable in CI:

```sh
qnx-doctor --fail-on error --format json . | tee audit.json
```

## Options

```text
qnx-doctor [options] [path ...]
  --format text|json     output format (default: text)
  --severity LEVEL       minimum severity to report: error, warning, info
  --fail-on LEVEL        exit 1 when findings at/above this severity exist
                         (default: warning; use "never" to never fail)
  --root DIR             resolve buildfile host paths against DIR too
  --max-image-size MB    image-size budget for BF021 (default: 64)
  --rules                list all rules and exit
  --explain RULE         explain one rule in detail and exit
  --version              print the version
```

## What it checks (and what it does not)

The full rule catalogue is in [`docs/RULES.md`](docs/RULES.md) — 42 rules,
each with the QNX documentation it is grounded in.

`qnx-doctor` is a **static auditor**: it reads your files, it never runs
`mkifs`, never compiles anything, and never needs a QNX licence, an SDP
installation, or a target. It analyses QNX 8.0 projects; the rules are
grounded in the SDP 8.0 docs but most also apply to 7.x buildfiles.

It does **not** check C/C++ source code, and it does not replace `mkifs`
itself — it catches the mistakes `mkifs` accepts silently (a typo'd
attribute, a duplicate target, a boot section without `procnto`).

## QNX version, target, host, toolchain

- **QNX version:** QNX SDP 8.0 (rules grounded in the 8.0 Utilities Reference
  and Programmer's Guide; most rules also apply to 7.x).
- **Target:** any QNX 8.0 target — the tool analyses buildfiles for x86_64,
  aarch64le, armle-v7 and the other documented CPUs; it does not need the
  target hardware.
- **Host:** any Linux / macOS / Windows host with Python 3.8+. No QNX host
  tools required.
- **Toolchain:** none. `qnx-doctor` is pure Python (standard library only).

## Validation

Validated against real public QNX projects — see
[`VALIDATION.md`](VALIDATION.md):

- **QNX sample project `rpi-gpio`** (gitlab.com/qnx/projects): 0 errors,
  0 warnings, 1 info note (no LICENSE file at the repo root).
- **LeanOpenQNX** (2,628 files incl. 198 `common.mk`): 4 errors, 69
  warnings, 12 info — every finding sampled and confirmed to be a genuine
  deviation from the documented QNX patterns (details in VALIDATION.md).
- **Built-in examples** in `examples/`: `good-project` is clean (exit 0);
  `bad-project` triggers 11 errors / 14 warnings / 2 info notes.
- **Test suite:** 43 unit tests, all passing (`python3 -m unittest
  discover -s tests`).

## Project layout

```text
qnx_doctor/        the tool (stdlib-only Python)
  buildfile.py     mkifs buildfile parser + BF rules
  makefile.py      common.mk / Makefile checks (MK rules)
  cmake.py         CMake / toolchain checks (CM rules)
  project.py       project-wide checks (PJ rules)
  rules.py         the documented rule catalogue
  report.py        text + JSON rendering
  cli.py           argument parsing, file discovery, exit codes
tests/             43 unit tests (fixtures in tests/, examples in examples/)
examples/          good-project (clean) and bad-project (deliberately broken)
docs/RULES.md      generated rule catalogue
VALIDATION.md      validation results against real QNX projects
```

## License

MIT — see [LICENSE](LICENSE).
