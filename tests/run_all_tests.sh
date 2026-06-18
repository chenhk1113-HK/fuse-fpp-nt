#!/bin/bash
# Bash runner for all v6d.6f math/unit tests.
# Each test is a standalone .jl file that exits 0 on pass, 1 on fail.

set +e
export PATH="/c/Users/lamkuenai/AppData/Local/Programs/Julia-1.12.6/bin:$PATH"

cd /c/Users/lamkuenai/projects/fuse-sandbox-nt

echo "════════════════════════════════════════════════════════════════════"
echo "v6d.6f Math & Static Verification Suite"
echo "════════════════════════════════════════════════════════════════════"
echo

pass=0
fail=0

run_test() {
    local name="$1"
    local file="$2"
    local shortout="$3"  # if "1", suppress stdout (just check exit)

    echo "▶▶▶ Running: $name"
    echo "─────────────────────────────────────────────────────────────────"
    if [ "$shortout" = "1" ]; then
        julia --startup-file=no "tests/$file" > /tmp/test_out.txt 2>&1
        rc=$?
    else
        julia --startup-file=no "tests/$file"
        rc=$?
    fi
    if [ $rc -eq 0 ]; then
        echo
        echo "  ✅ $name — PASS"
        pass=$((pass + 1))
    else
        echo
        echo "  ❌ $name — FAIL (exit $rc)"
        fail=$((fail + 1))
    fi
    echo
}

run_test "F1 units fix (BPM source inspection)"      "test_units_f1_standalone.jl"   1
run_test "F1 units fix (quantitative, mock BPM)"     "test_units_f1_quantitative.jl" 1
run_test "F2 P_SOL fallback math"                    "test_psol_f2_math.jl"          1
run_test "H98 / IPB98(y,2) canonical equivalence"    "test_h98_canonical.jl"         1
run_test "Over-radiation diagnostic (hand calc)"     "test_overradiation_diagnostic.jl" 1
run_test "F3 static analysis"                        "test_f3_static_analysis.jl"    1

echo "════════════════════════════════════════════════════════════════════"
echo "SUMMARY"
echo "════════════════════════════════════════════════════════════════════"
echo "  ✅ PASS: $pass"
echo "  ❌ FAIL: $fail"
echo

if [ $fail -eq 0 ]; then
    echo "All tests PASSED ✅"
    exit 0
else
    echo "$fail test(s) FAILED"
    exit 1
fi