# Devpost submission draft — qnx-doctor

> Prepared for Umer to paste into the Devpost submission form. Do NOT submit
> from here — Devpost account, public repo, YouTube video and the form itself
> are Umer's steps.

## Title

qnx-doctor — a QNX 8.0 project linter and buildfile auditor

## Category

Developer Tooling & Host Tools

## Tagline

Catch the mistakes mkifs accepts silently — audit any QNX 8.0 project on
your host, no licence or target needed.

## Description

Building a QNX OS image is unforgiving in a quiet way: `mkifs` accepts a
buildfile with a typo'd attribute, a duplicate target, or a boot section
that never starts `procnto` — and you only find out when the image does not
boot. The QNX recursive makefile system is the same: a `common.mk` without
`qtargets.mk`, C++ flags in `CCFLAGS`, or a hardcoded `/opt/qnx800` path
fails late, or builds for the wrong machine.

qnx-doctor is a host-side linter for QNX 8.0 projects. Point it at a project
directory and it audits:

- **mkifs buildfiles** (`.build` / `.bld`) — 22 rules: unknown attributes,
  split attribute groups, bad permissions, duplicate target paths, a boot
  section with no `procnto`, a missing or empty startup script, unclosed
  inline files, unknown CPUs, missing host files, oversized images.
- **QNX recursive makefiles** (`common.mk` / `Makefile`) — 11 rules:
  missing `qtargets.mk`, missing QCONFIG guard, C++ flags in `CCFLAGS`,
  hardcoded SDP paths, native `gcc` instead of `qcc`, unknown `qcc -V`
  variants, missing `USEFILE` sources.
- **CMake QNX toolchains** — 5 rules: missing QNX toolchain file, wrong
  `CMAKE_SYSTEM_NAME` / version, host compiler instead of `qcc`.
- **The project as a whole** — 4 rules: a README that claims QNX with no
  QNX build artifacts behind it, a buildfile with nothing that builds its
  binaries, a missing LICENSE or README.

Every finding carries the rule id, the exact line, a plain-language
explanation, and a suggested fix — plus a link to the QNX documentation the
rule is grounded in. Output is human-readable text or JSON for CI, with
linter-style exit codes (`0` clean, `1` findings, `2` usage error).

It is pure Python 3.8+ standard library — no dependencies, no QNX licence,
no SDP installation, no target hardware, no QEMU. It reads files; it never
runs `mkifs` or compiles anything.

Validated against real public QNX projects: the QNX sample project `rpi-gpio`
passes clean, and a full scan of LeanOpenQNX (2,628 files) finishes in under
a second with every sampled finding confirmed as a genuine deviation from the
documented QNX patterns. See VALIDATION.md in the repo. The test suite has
43 unit tests, all passing.

## What it does / how to run it (for the "instructions" field)

```sh
# No install needed (Python 3.8+, no dependencies):
python3 -m qnx_doctor path/to/your-qnx-project

# Or install:
pip install .
qnx-doctor path/to/your-qnx-project

# JSON for CI:
qnx-doctor --format json --fail-on error .
```

- **QNX version:** QNX SDP 8.0 (rules grounded in the 8.0 docs; most also
  apply to 7.x).
- **Target:** any QNX 8.0 target (x86_64, aarch64le, armle-v7, ...); the tool
  runs on the host and needs no target hardware.
- **Host:** Linux / macOS / Windows with Python 3.8+.
- **Toolchain:** none — pure Python, standard library only.

## Demo video plan (< 3 min)

1. (0:00) Run `qnx-doctor examples/good-project` — clean, exit 0.
2. (0:30) Run `qnx-doctor examples/bad-project` — errors and warnings with
   rule ids, lines, and fix suggestions.
3. (1:15) `qnx-doctor --explain BF010` — one rule explained in full.
4. (1:45) Run it on the real QNX sample `rpi-gpio` — clean.
5. (2:15) `qnx-doctor --format json` piped to a file — CI usage.
6. (2:45) Closing: 42 rules, no licence needed, MIT licensed.

## Links to fill in on submission

- Public repo URL: (Umer creates the public repo under sweetpk74 and pastes
  the URL here)
- Demo video URL: (Umer uploads the <3-min video as Public on YouTube and
  pastes the URL here)
- License: MIT (LICENSE file at the repo root)
