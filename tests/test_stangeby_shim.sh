#!/usr/bin/env bash
# Test: Stangeby shim fields present and correct.
# Wrapper around the original test_stangeby_shim.py.
#
# Usage: bash tests/test_stangeby_shim.sh <lengyel-json> <stangeby-unseeded-json> <stangeby-seeded-json>

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

if [ -f "$REPO_ROOT/test_stangeby_shim.py" ]; then
    python3 "$REPO_ROOT/test_stangeby_shim.py" "$@"
else
    echo "[test_stangeby_shim] SKIP: $REPO_ROOT/test_stangeby_shim.py not found"
    exit 0
fi
