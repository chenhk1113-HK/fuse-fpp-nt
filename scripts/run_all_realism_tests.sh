#!/usr/bin/env bash
# run_all_realism_tests.sh — single regression gate for the v6d.7-realism
# iteration (cycle-7 addendum, reviewer fuse10.docx Tier 2 item #2).
#
# Runs all three realism-iteration test suites in sequence; exits non-zero
# if any suite fails. Per-suite summary printed for triage.
#
# Usage:
#   ./scripts/run_all_realism_tests.sh
#   python scripts/run_all_realism_tests.sh     # also works (auto-detects bash)
#
# Returns:
#   exit 0 if all suites pass
#   exit 1 if any suite fails
#   exit 2 if a suite script is missing (sanity check)

set -e

# Locate project root even if called from anywhere (MSYS/Git-Bash safe)
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]:-$0}" )" && pwd )"
PROJECT_ROOT="$( cd "$SCRIPT_DIR/.." && pwd )"

# Use the canonical project Python (Python314; hermes-agent venv blocked by
# Device Guard per the hermes-telegram-send-large skill pitfall 2026-07-06).
# Falls back to `python` on PATH if Python314 not found (e.g., on a fresh
# WSL setup or another host).
if [ -x "/c/Python314/python.exe" ]; then
    PYTHON="/c/Python314/python.exe"
else
    PYTHON="python"
fi

cd "$PROJECT_ROOT"

echo "================================================================"
echo "v6d.7-realism regression gate (cycle-7 addendum)"
echo "Project root: $PROJECT_ROOT"
echo "Python:       $PYTHON"
echo "================================================================"
echo

declare -a SUITES=(
    "tests/test_realism_score.py"
    "tests/test_radiation_budget.py"
    "tests/test_diagnostic_factors.py"
)

declare -a RESULTS
EXIT_CODE=0

for suite in "${SUITES[@]}"; do
    if [ ! -f "$suite" ]; then
        echo "!! MISSING: $suite" >&2
        RESULTS+=("$suite: MISSING")
        EXIT_CODE=2
        continue
    fi
    echo "=== Running $suite ==="
    if "$PYTHON" "$suite"; then
        RESULTS+=("$suite: PASS")
    else
        RESULTS+=("$suite: FAIL (exit $?)")
        EXIT_CODE=1
    fi
    echo
done

echo "================================================================"
echo "Regression gate summary"
echo "================================================================"
for r in "${RESULTS[@]}"; do
    echo "  $r"
done
echo "================================================================"

if [ $EXIT_CODE -eq 0 ]; then
    echo "All realism-iteration test suites GREEN."
else
    echo "Regression gate FAILED (exit $EXIT_CODE). Investigate before shipping."
fi

exit $EXIT_CODE
