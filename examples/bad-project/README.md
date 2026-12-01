# Example QNX 8.0 project (deliberately broken)

The same shape as `../good-project`, but the buildfile and common.mk are
full of mistakes. Run qnx-doctor on this directory to see the findings:

```sh
qnx-doctor examples/bad-project
```

Every finding maps to a rule in `docs/RULES.md`.
