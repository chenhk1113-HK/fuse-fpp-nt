#!/usr/bin/env bash
# Test: Engine + BPM source files parse cleanly.
# Wrapper around code/parse_check.jl + code/parse_check_v3.jl.
#
# Usage: bash tests/test_engine_parses.sh

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

cd "$REPO_ROOT"

if ! command -v julia >/dev/null 2>&1; then
    echo "[test_engine_parses] SKIP: julia not on PATH"
    exit 0
fi

# Files to check
JL_FILES=(
    "code/server/fuse_engine.jl"
    "code/tests/test_nt.jl"
    "code/tests/test_nt2.jl"
    "code/tests/test_nt3.jl"
    "code/parse_check.jl"
    "code/parse_only.jl"
    "code/parse_v2.jl"
    "code/probe_divertor.jl"
    "code/tabulate_results.jl"
)

if [ -d "/c/Users/lamkuenai/projects/BoundaryPlasmaModels.jl" ]; then
    BPM_FILES=(
        "/c/Users/lamkuenai/projects/BoundaryPlasmaModels.jl/src/LengyelModel/Lengyel_from_dd.jl"
        "/c/Users/lamkuenai/projects/BoundaryPlasmaModels.jl/src/StangebyModel/Stangeby_from_dd.jl"
    )
    JL_FILES+=("${BPM_FILES[@]}")
fi

ERRORS=0
TOTAL=${#JL_FILES[@]}

echo "[test_engine_parses] checking $TOTAL .jl file(s)..."

for f in "${JL_FILES[@]}"; do
    if [ -f "$f" ]; then
        if julia --startup-file=no -e "Meta.parse(read(\"$f\", String))" >/dev/null 2>&1; then
            echo "  [OK]   $f"
        else
            echo "  [FAIL] $f"
            julia --startup-file=no -e "Meta.parse(read(\"$f\", String))" 2>&1 | head -3
            ERRORS=$((ERRORS + 1))
        fi
    else
        echo "  [SKIP] $f (not found)"
    fi
done

echo
if [ $ERRORS -gt 0 ]; then
    echo "[test_engine_parses] FAILED: $ERRORS / $TOTAL file(s) had parse errors"
    exit 1
else
    echo "[test_engine_parses] PASSED"
    exit 0
fi
