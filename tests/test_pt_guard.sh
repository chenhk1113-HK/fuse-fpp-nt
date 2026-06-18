#!/usr/bin/env bash
# Test: PT-GUARD behavior on NT vs PT.
# Wrapper around the original test_pt_guard.py.
#
# Usage: bash tests/test_pt_guard.sh <path-to-NT-json> <path-to-PT-json>

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

if [ -f "$REPO_ROOT/test_pt_guard.py" ]; then
    python3 "$REPO_ROOT/test_pt_guard.py" "$@"
else
    echo "[test_pt_guard] SKIP: $REPO_ROOT/test_pt_guard.py not found"
    exit 0
fi
