#!/usr/bin/env bash
# qnx-doctor demo script — the commands shown in the <3-min demo video.
# Run from the qnx-doctor directory:
#     ./demo.sh
# It only reads files; nothing is installed or modified.
set -u
cd "$(dirname "$0")"

echo "=== 1. A clean QNX project: no findings, exit 0 ==="
python3 -m qnx_doctor examples/good-project
echo "exit code: $?"
echo

echo "=== 2. A broken QNX project: errors, warnings, fix suggestions ==="
python3 -m qnx_doctor examples/bad-project || true
echo

echo "=== 3. One rule, explained in full ==="
python3 -m qnx_doctor --explain BF010
echo

echo "=== 4. JSON output for CI ==="
python3 -m qnx_doctor examples/bad-project --format json | head -20
