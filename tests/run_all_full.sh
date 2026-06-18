#!/usr/bin/env bash
# Run the full test suite (requires julia + WSL for Tier-3 / NT runs).
# Includes everything in run_all_quick.sh PLUS the suite-level runners.
#
# Usage: bash tests/run_all_full.sh
# Exit code 0 = all pass, 1 = at least one fail.

set -e

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

cd "$REPO_ROOT"

# First run the quick tests
bash tests/run_all_quick.sh
QUICK_RC=$?

# Then run the suite-level tests (require julia + WSL)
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

# 6. Tier-3 Lengyel sweep (requires julia + WSL + FPP build env)
if [ -x "code/server/run_tier3_lengyel.sh" ]; then
    run_test "tier3_lengyel_sweep" "bash code/server/run_tier3_lengyel.sh"
else
    echo
    echo "================================================================"
    echo "TEST: tier3_lengyel_sweep (SKIPPED — no run_tier3_lengyel.sh)"
    echo "================================================================"
    SKIP=$((SKIP + 1))
fi

# Summary
echo
echo "================================================================"
echo "FULL TEST SUMMARY (SUITE-LEVEL)"
echo "================================================================"
echo "  PASS: $PASS"
echo "  FAIL: $FAIL"
echo "  SKIP: $SKIP"
echo "================================================================"

if [ $FAIL -gt 0 ] || [ $QUICK_RC -ne 0 ]; then
    exit 1
else
    exit 0
fi
