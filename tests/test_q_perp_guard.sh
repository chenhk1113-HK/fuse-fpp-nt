#!/bin/bash
# test_q_perp_guard.sh — q_perp guard (reviewer spec 2026-06-18).
#
# Fails if q_perp_peak_MWm2 > 1e4 AND pt_guard_triggered == false.
# This catches a class of bugs where the IDS returns a massive number
# (units bug, scale bug) and the engine doesn't fire the PT-GUARD.
#
# Usage:
#   bash test_q_perp_guard.sh <result.json>
#   bash test_q_perp_guard.sh <dir/>     (recursive *.json)
#
# Threshold: QPERP_CEILING_MW m^-2 (default 10000)
# Exit: 0 if all pass, 1 if any fail.

set -u
QPERP_CEILING_MW=${QPERP_CEILING_MW:-10000}

check_one() {
    local json="$1"
    python3 - "$json" "$QPERP_CEILING_MW" <<'PYEOF'
import json, sys, os
path, ceiling = sys.argv[1], float(sys.argv[2])
with open(path) as f:
    d = json.load(f)
q   = d.get("q_perp_peak_MWm2", None)
ptg = d.get("pt_guard_triggered", None)
status = "?"
if q is None:
    status = "SKIP (q_perp_peak_MWm2 missing)"
elif q > ceiling and ptg is False:
    status = f"FAIL: q_perp={q:.2e} MW/m² > {ceiling:.0f} AND pt_guard_triggered=false"
elif q > ceiling:
    status = f"PASS (q_perp={q:.2e} > ceiling but PT-GUARD correctly fired)"
else:
    status = f"PASS (q_perp={q:.2f} MW/m² within ceiling)"
print(f"  {path}")
print(f"    q_perp_peak_MWm2 = {q}")
print(f"    pt_guard_triggered = {ptg}")
print(f"    {status}")
sys.exit(0 if status.startswith("PASS") or status.startswith("SKIP") else 1)
PYEOF
}

paths=("$@")
if [ ${#paths[@]} -eq 0 ]; then
    echo "Usage: bash test_q_perp_guard.sh <result.json> [<dir/> ...]"
    echo "Env:  QPERP_CEILING_MW (default 10000)"
    exit 1
fi

expanded=()
for p in "${paths[@]}"; do
    if [ -d "$p" ]; then
        while IFS= read -r -d '' f; do
            expanded+=("$f")
        done < <(find "$p" -type f -name "*.json" -print0)
    else
        expanded+=("$p")
    fi
done

echo "Checking ${#expanded[@]} file(s) against q_perp ceiling ${QPERP_CEILING_MW} MW/m²"
fail=0
for p in "${expanded[@]}"; do
    if ! check_one "$p"; then
        fail=$((fail+1))
    fi
done

echo
echo "Failed: $fail / ${#expanded[@]}"
[ $fail -eq 0 ] && exit 0 || exit 1