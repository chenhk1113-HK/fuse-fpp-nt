#!/usr/bin/env bash
# Test: CI guard — catches 4.4×10⁴ MW/m² PT garbage regression.
# Wrapper around the original test_ci_guard.py.
#
# Usage: bash tests/test_ci_guard.sh [path-to-fuse_result.json]
#        bash tests/test_ci_guard.sh  # uses /tmp/fuse_result.json

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"
JSON_PATH="${1:-/tmp/fuse_result.json}"

if [ ! -f "$REPO_ROOT/test_ci_guard.py" ]; then
    echo "[test_ci_guard] SKIP: $REPO_ROOT/test_ci_guard.py not found"
    exit 0
fi

python3 "$REPO_ROOT/test_ci_guard.py" "$JSON_PATH"
