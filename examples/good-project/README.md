# Example QNX 8.0 project (clean)

A tiny example project that qnx-doctor reports as clean. It targets
QNX 8.0 on x86_64 (QEMU) and contains:

- `common.mk` — the canonical QNX recursive-makefile fragment
- `wc.c` — a small C program (built by the QNX makefile system)
- `good.build` — a clean mkifs buildfile for the boot image
- `Makefile` — top-level makefile

Build (needs QNX SDP 8.0 on the host):

```sh
source ~/qnx800/qnxsdp-env.sh
make
mkifs good.build good.ifs
```
