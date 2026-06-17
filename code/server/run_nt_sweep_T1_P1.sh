#!/bin/bash
# Re-run Tier-1 sweep with P1-fixed engine.
# Same configs as before. Sequential.
set -e

WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
SWEEP_TAG="sweepT1P1"
TODAY=$(date +%Y%m%d)

CONFIGS=(
  "dn0p10:-0.10"
  "dn0p20:-0.20"
  "dn0p30:-0.30"
  "dn0p40:-0.40"
)

echo "=== NT Triangularity Sweep (Tier-1, P1-fixed) ==="
echo "  started: $(date '+%Y-%m-%d %H:%M:%S')"
echo "  configs: ${#CONFIGS[@]}"
echo ""

SUMMARY="$OUT_BASE/../sweep_${SWEEP_TAG}_${TODAY}.csv"
echo "config,delta_requested,run_status,run_failure_category,Te0_keV,Ti0_keV,ne0_1e20,ip_resolved_MA,R0_m,Pfus_MW,Paux_MW,Palpha_MW,Prad_MW,Q,q_valid,wall_seconds,started_at,ended_at" > "$SUMMARY"

for cfg in "${CONFIGS[@]}"; do
  label="${cfg%%:*}"
  delta="${cfg##*:}"

  TS=$(date +%Y%m%d_%H%M%S)
  T_START=$(date +%s)
  RUN_DIR="$OUT_BASE/${TS}_FPP_b4.7_i8.0_${label}_P1"
  mkdir -p "$RUN_DIR"

  echo ""
  echo "=== [$label] starting at $(date '+%H:%M:%S') | delta=$delta | dir=$RUN_DIR ==="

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

  RESULT="$RUN_DIR/fuse_result.json"
  if [ -f "$RESULT" ]; then
    CSV_LINE=$(python3 -c "
import json
with open('$RESULT') as f:
    d = json.load(f)
def get(k, default='NaN'):
    v = d.get(k, default)
    if v is None: return 'NaN'
    return v
print(f\"{get('delta_requested')},{get('run_status')},{get('run_failure_category','')},{get('Te0_keV')},{get('Ti0_keV')},{get('ne0')},{get('ip_MA')},{get('R0_m')},{get('Pfus_MW')},{get('Paux_thermal_MW')},{get('Palpha_MW')},{get('Prad_tot_MW')},{get('Q')},{get('q_valid')},$WALL,$(date -d @$T_START '+%Y-%m-%dT%H:%M:%S'),$(date -d @$T_END '+%Y-%m-%dT%H:%M:%S')\")
")
    echo "$label,$CSV_LINE" >> "$SUMMARY"
    echo "  [$label] result written to summary"
  else
    echo "  [$label] WARNING: no fuse_result.json in $RUN_DIR"
    echo "$label,$delta,NO_RESULT,,NaN,NaN,NaN,NaN,NaN,NaN,NaN,NaN,NaN,NaN,False,$WALL,$(date -d @$T_START '+%Y-%m-%dT%H:%M:%S'),$(date -d @$T_END '+%Y-%m-%dT%H:%M:%S')" >> "$SUMMARY"
  fi

  if [ -f "$RESULT" ]; then
    python3 -c "
import json
with open('$RESULT') as f:
    d = json.load(f)
print(f'  [$label] status={d.get(\"run_status\")} Q={d.get(\"Q\")} Pfus={d.get(\"Pfus_MW\")} Paux={d.get(\"Paux_thermal_MW\")} wall={$WALL}s')
print(f'  [$label] q_valid={d.get(\"q_valid\")} pfus_src={d.get(\"pfus_source\")} paux_src={d.get(\"paux_source\")} delta_src={d.get(\"delta_source\")}')
"
  fi

  echo "  [$label] finished (exit=$RC, wall=${WALL}s) at $(date '+%H:%M:%S')"
  sleep 5
done

echo ""
echo "=== SWEEP COMPLETE ==="
echo "  finished: $(date '+%Y-%m-%d %H:%M:%S')"
echo "  summary : $SUMMARY"
echo ""
echo "=== Summary CSV ==="
cat "$SUMMARY"
