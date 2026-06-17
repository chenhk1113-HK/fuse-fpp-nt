#!/bin/bash
# Smoke test of P1 fix on δ=-0.1
WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUT_BASE/${TS}_FPP_b4.7_i8.0_dn0p10_P1FIX"

mkdir -p "$RUN_DIR"
echo "=== P1 fix smoke test: δ=-0.1 ==="
echo "  dir: $RUN_DIR"
echo "  started: $(date '+%Y-%m-%d %H:%M:%S')"

"$WSL_RUNTIME/.juliaup/bin/julia" "$WSL_RUNTIME/fuse_engine.jl" \
  --machine FPP \
  --ip 8.0 \
  --b0 4.7 \
  --paux 90.0 \
  --kappa 1.85 \
  --delta -0.1 \
  --q95 3.5 \
  --df 0.5 \
  --nt-h98 1.25 \
  --nt-h98-enabled true \
  --output-dir "$RUN_DIR" \
  > "$WSL_RUNTIME/run_p1fix_dn0p10.log" 2>&1

RC=$?
echo ""
echo "=== Exit=$RC, ended at $(date '+%H:%M:%S') ==="
echo ""
echo "=== Result.json key fields ==="
python3 -c "
import json
with open('$RUN_DIR/fuse_result.json') as f:
    d = json.load(f)
print(f'  Q              = {d.get(\"Q\")}  <- expect ~4.64 if P1 fix worked')
print(f'  q_valid        = {d.get(\"q_valid\")}  <- expect True')
print(f'  Pfus_MW        = {d.get(\"Pfus_MW\")}  <- expect ~241')
print(f'  pfus_source    = {d.get(\"pfus_source\")}  <- expect bop_fusion_power')
print(f'  Paux_thermal_MW= {d.get(\"Paux_thermal_MW\")}  <- expect ~52')
print(f'  paux_source    = {d.get(\"paux_source\")}  <- expect heating_current_drive_total')
print(f'  Palpha_MW      = {d.get(\"Palpha_MW\")}  <- expect ~48')
print(f'  Prad_tot_MW    = {d.get(\"Prad_tot_MW\")}  <- negative is OK (physics convention)')
print(f'  Psol_MW        = {d.get(\"Psol_MW\")}  <- expect >0 (real SOL power)')
print(f'  P_over_R0_MWm  = {d.get(\"P_over_R0_MWm\")}  <- divertor heat flux')
print(f'  delta_resolved = {d.get(\"delta_resolved\")}  <- expect -0.1')
print(f'  delta_source   = {d.get(\"delta_source\")}  <- expect requested_fallback')
print(f'  delta_valid    = {d.get(\"delta_valid_for_q\")}  <- expect True')
print(f'  run_status     = {d.get(\"run_status\")}  <- expect OK')
"
echo ""
echo "=== Tail of log ==="
tail -10 "$WSL_RUNTIME/run_p1fix_dn0p10.log"
