#!/bin/bash
# Tier-2: Ne fraction sweep on δ=-0.1, -0.3, +0.5 (PT)
# Goal: find Ne fraction where P_sol/R0 < 15 MW/m while keeping Q > 3
# 5 Ne fractions × 3 deltas = 15 runs ≈ 3.75 hr sequential
# Each run ~15 min wall
set -e

WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
SWEEP_TAG="sweepT2Ne"
TODAY=$(date +%Y%m%d)

# (label, delta, ne_fraction, kapppa, ip)
CONFIGS=(
  # NT δ=-0.1 sweep
  "dn0p10_ne0.00:-0.10:0.00"
  "dn0p10_ne0.01:-0.10:0.01"
  "dn0p10_ne0.02:-0.10:0.02"
  "dn0p10_ne0.03:-0.10:0.03"
  "dn0p10_ne0.05:-0.10:0.05"
  # NT δ=-0.3 sweep
  "dn0p30_ne0.00:-0.30:0.00"
  "dn0p30_ne0.01:-0.30:0.01"
  "dn0p30_ne0.02:-0.30:0.02"
  "dn0p30_ne0.03:-0.30:0.03"
  "dn0p30_ne0.05:-0.30:0.05"
  # PT δ=+0.5 reference
  "dp0p50_ne0.00:+0.50:0.00"
  "dp0p50_ne0.02:+0.50:0.02"
  "dp0p50_ne0.05:+0.50:0.05"
)

echo "=== Tier-2 Ne-fraction sweep ==="
echo "  started: $(date '+%Y-%m-%d %H:%M:%S')"
echo "  configs: ${#CONFIGS[@]}"
echo ""

SUMMARY="$OUT_BASE/../sweep_${SWEEP_TAG}_${TODAY}.csv"
echo "config,delta,ne_fraction,run_status,Q,Pfus_MW,Paux_MW,Prad_MW,q_perp_peak_MWm2,power_incident_MW,lambda_q_mm,wall_seconds,started_at,ended_at" > "$SUMMARY"

for cfg in "${CONFIGS[@]}"; do
  label="${cfg%%:*}"
  rest="${cfg#*:}"
  delta="${rest%:*}"
  ne="${rest##*:}"

  TS=$(date +%Y%m%d_%H%M%S)
  T_START=$(date +%s)
  RUN_DIR="$OUT_BASE/${TS}_FPP_b4.7_i8.0_${label}_DIV"
  mkdir -p "$RUN_DIR"

  echo ""
  echo "=== [$label] starting at $(date '+%H:%M:%S') | delta=$delta | ne=$ne | dir=$RUN_DIR ==="

  # H98=1.0 for PT (regular H-mode), 1.25 for NT (weaker H98 since no ELMs)
  if (( $(echo "$delta < 0" | bc -l) )); then
    H98_FLAG="--nt-h98 1.25 --nt-h98-enabled true"
  else
    H98_FLAG="--nt-h98 1.0 --nt-h98-enabled false"
  fi

  "$WSL_RUNTIME/.juliaup/bin/julia" "$WSL_RUNTIME/fuse_engine.jl" \
    --machine FPP \
    --ip 8.0 \
    --b0 4.7 \
    --paux 90.0 \
    --kappa 1.85 \
    --delta "$delta" \
    --q95 3.5 \
    --df 0.5 \
    $H98_FLAG \
    --divertor-model slcoupled \
    --ne-fraction "$ne" \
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
print(f\"{$delta},{$ne},{get('run_status')},{get('Q')},{get('Pfus_MW')},{get('Paux_thermal_MW')},{get('Prad_tot_MW')},{get('q_perp_peak_MWm2')},{get('power_incident_MW')},{get('lambda_q_mm')},$WALL,$(date -d @$T_START '+%Y-%m-%dT%H:%M:%S'),$(date -d @$T_END '+%Y-%m-%dT%H:%M:%S')\")
")
    echo "$label,$CSV_LINE" >> "$SUMMARY"
  fi

  if [ -f "$RESULT" ]; then
    python3 -c "
import json
with open('$RESULT') as f:
    d = json.load(f)
print(f'  [$label] Q={d.get(\"Q\")} q_perp={d.get(\"q_perp_peak_MWm2\")} Pinc={d.get(\"power_incident_MW\")} lambda={d.get(\"lambda_q_mm\")} wall={$WALL}s')
"
  fi
  echo "  [$label] finished (exit=$RC, wall=${WALL}s) at $(date '+%H:%M:%S')"
  sleep 5
done

echo ""
echo "=== SWEEP COMPLETE ==="
echo "  summary: $SUMMARY"
cat "$SUMMARY"
