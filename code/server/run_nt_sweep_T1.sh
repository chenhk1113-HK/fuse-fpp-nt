#!/bin/bash
# NT Triangularity Sweep — Tier 1 of the post-review roadmap
# Fixed baseline: B0=4.7T, ip=8.0MA, paux=90MW, kappa=1.85, H98=1.25, q95=3.5
# Variable: delta in {-0.1, -0.2, -0.3, -0.4}
# Purpose: Map where the QED J_t non-monotonicity wall hits in NT.
#
# 4 runs, sequential. Each ~14 min wall. ~1 hr total.
# Each run writes its own /tmp/fuse_* files; engine's /tmp cleanup
# block (line ~145) clears stale ones at startup.

set -e

WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
SWEEP_TAG="sweepT1"
TODAY=$(date +%Y%m%d)

# Configs: delta_label, delta_value
CONFIGS=(
  "dn0p10:-0.10"
  "dn0p20:-0.20"
  "dn0p30:-0.30"
  "dn0p40:-0.40"
)

echo "=== NT Triangularity Sweep (Tier 1) ==="
echo "  started: $(date '+%Y-%m-%d %H:%M:%S')"
echo "  configs: ${#CONFIGS[@]}"
echo ""

# Sweep summary file (per-run, append)
SUMMARY="$OUT_BASE/../sweep_${SWEEP_TAG}_${TODAY}.csv"
echo "config,delta_requested,run_status,run_failure_category,Te0_keV,Ti0_keV,ne0_1e20,ip_resolved_MA,R0_m,Q,wall_seconds,started_at,ended_at" > "$SUMMARY"

for cfg in "${CONFIGS[@]}"; do
  label="${cfg%%:*}"
  delta="${cfg##*:}"

  TS=$(date +%Y%m%d_%H%M%S)
  T_START=$(date +%s)
  RUN_DIR="$OUT_BASE/${TS}_FPP_b4.7_i8.0_${label}"
  mkdir -p "$RUN_DIR"

  echo ""
  echo "=== [$label] starting at $(date '+%H:%M:%S') | delta=$delta | dir=$RUN_DIR ==="

  # Launch and wait (sequential, foreground)
  "$WSL_RUNTIME/.juliaup/bin/julia" "$WSL_RUNTIME/fuse_engine.jl" \
    --machine FPP \
    --ip 8.0 \
    --b0 4.7 \
    --paux 90.0 \
    --kappa 1.85 \
    --delta "$delta" \
    --q95 3.5 \
    --df 0.5 \
    --nt-h98 1.25 \
    --nt-h98-enabled true \
    --output-dir "$RUN_DIR" \
    > "$WSL_RUNTIME/run_${SWEEP_TAG}_${label}.log" 2>&1

  RC=$?
  T_END=$(date +%s)
  WALL=$((T_END - T_START))

  # Extract result.json fields
  RESULT="$RUN_DIR/fuse_result.json"
  if [ -f "$RESULT" ]; then
    # Use python for robust JSON parsing (jq not always available in WSL)
    CSV_LINE=$(python3 -c "
import json
with open('$RESULT') as f:
    d = json.load(f)
def get(k, default='NaN'):
    v = d.get(k, default)
    if v is None: return 'NaN'
    return v
print(f\"{get('delta_requested')},{get('run_status')},{get('run_failure_category','')},{get('Te0_keV')},{get('Ti0_keV')},{get('ne0')},{get('ip_MA')},{get('R0_m')},{get('Q')},$WALL,$(date -d @$T_START '+%Y-%m-%dT%H:%M:%S'),$(date -d @$T_END '+%Y-%m-%dT%H:%M:%S')\")
")
    echo "$label,$CSV_LINE" >> "$SUMMARY"
    echo "  [$label] result written to summary"
  else
    echo "  [$label] WARNING: no fuse_result.json in $RUN_DIR"
    echo "$label,$delta,NO_RESULT,,NaN,NaN,NaN,NaN,NaN,NaN,$WALL,$(date -d @$T_START '+%Y-%m-%dT%H:%M:%S'),$(date -d @$T_END '+%Y-%m-%dT%H:%M:%S')" >> "$SUMMARY"
  fi

  # Show key result
  if [ -f "$RESULT" ]; then
    python3 -c "
import json
with open('$RESULT') as f:
    d = json.load(f)
print(f'  [$label] status={d.get(\"run_status\")} Q={d.get(\"Q\")} Te0={d.get(\"Te0_keV\")} ne0={d.get(\"ne0\")} wall={$WALL}s')
print(f'  [$label] failure_cat={d.get(\"run_failure_category\")} mode={d.get(\"run_mode\")}')
"
  fi

  echo "  [$label] finished (exit=$RC, wall=${WALL}s) at $(date '+%H:%M:%S')"

  # Brief pause for cleanup
  sleep 5
done

echo ""
echo "=== SWEEP COMPLETE ==="
echo "  finished: $(date '+%Y-%m-%d %H:%M:%S')"
echo "  summary : $SUMMARY"
echo ""
echo "=== Summary CSV ==="
cat "$SUMMARY"
