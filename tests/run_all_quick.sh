#!/usr/bin/env bash
# Run all quick tests (no julia runtime required, just static checks).
# Suitable for pre-commit / pre-tag gate.
#
# Usage: bash tests/run_all_quick.sh
# Exit code 0 = all pass, 1 = at least one fail.

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

cd "$REPO_ROOT"

PASS=0
FAIL=0
SKIP=0

run_test() {
    local name="$1"
    local cmd="$2"
    echo
    echo "================================================================"
    echo "TEST: $name"
    echo "CMD:  $cmd"
    echo "================================================================"
    if eval "$cmd"; then
        echo "[OK]   $name"
        PASS=$((PASS + 1))
    else
        local rc=$?
        if [ $rc -eq 0 ]; then
            echo "[SKIP] $name"
            SKIP=$((SKIP + 1))
        else
            echo "[FAIL] $name (rc=$rc)"
            FAIL=$((FAIL + 1))
        fi
    fi
}

# 1. Engine parse-check (will SKIP if julia not on PATH)
run_test "engine_parses" "bash tests/test_engine_parses.sh"

# 2. CI guard (needs a result JSON; will fail if no JSON present)
if [ -f "/tmp/fuse_result.json" ]; then
    run_test "ci_guard" "bash tests/test_ci_guard.sh /tmp/fuse_result.json"
else
    echo
    echo "================================================================"
    echo "TEST: ci_guard (SKIPPED — no /tmp/fuse_result.json)"
    echo "================================================================"
    SKIP=$((SKIP + 1))
fi

# 3. IPB98(y,2) canonical (can run on result JSON if present)
if [ -f "/tmp/fuse_result.json" ]; then
    run_test "ipb98y2_canonical" "python3 tests/test_ipb98y2_canonical.py /tmp/fuse_result.json"
else
    echo
    echo "================================================================"
    echo "TEST: ipb98y2_canonical (SKIPPED — no /tmp/fuse_result.json)"
    echo "================================================================"
    SKIP=$((SKIP + 1))
fi

# 4. q_rad < 5% regression (needs 2 stangeby JSONs)
if [ -f "/tmp/stangeby_unseeded.json" ] && [ -f "/tmp/stangeby_seeded.json" ]; then
    run_test "qrad_regression" "python3 tests/test_qrad_regression.py /tmp/stangeby_unseeded.json /tmp/stangeby_seeded.json"
else
    echo
    echo "================================================================"
    echo "TEST: qrad_regression (SKIPPED — need /tmp/stangeby_{unseeded,seeded}.json)"
    echo "================================================================"
    SKIP=$((SKIP + 1))
fi

# 5. Boundary closed-curve (needs equilibrium JSON)
if [ -f "/tmp/equilibrium.json" ]; then
    run_test "boundary_closed_curve" "python3 tests/test_boundary_closed_curve.py /tmp/equilibrium.json"
else
    echo
    echo "================================================================"
    echo "TEST: boundary_closed_curve (SKIPPED — no /tmp/equilibrium.json)"
    echo "================================================================"
    SKIP=$((SKIP + 1))
fi

# Summary
echo
echo "================================================================"
echo "QUICK TEST SUMMARY"
echo "================================================================"
echo "  PASS: $PASS"
echo "  FAIL: $FAIL"
echo "  SKIP: $SKIP"
echo "================================================================"

if [ $FAIL -gt 0 ]; then
    exit 1
else
    exit 0
fi
