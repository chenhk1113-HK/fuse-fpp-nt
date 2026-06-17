#!/bin/bash
# Divertor smoke test: δ=-0.1 with 2% Ne seeding.
# If the divertor model works, we should see q_perp_peak in result.json.
WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUT_BASE/${TS}_FPP_b4.7_i8.0_dn0p10_DIV"

mkdir -p "$RUN_DIR"
echo "=== Divertor smoke test: δ=-0.1, 2% Ne, model=slcoupled ==="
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
  --divertor-model slcoupled \
  --ne-fraction 0.02 \
  --output-dir "$RUN_DIR" \
  > "$WSL_RUNTIME/run_div_dn0p10.log" 2>&1

RC=$?
echo ""
echo "=== Exit=$RC, ended at $(date '+%H:%M:%S') ==="
echo ""
echo "=== Result.json key fields ==="
python3 -c "
import json
with open('$RUN_DIR/fuse_result.json') as f:
    d = json.load(f)
print(f'  Q              = {d.get(\"Q\")}  <- expect ~4.6 (Ne may shift slightly)')
print(f'  Pfus_MW        = {d.get(\"Pfus_MW\")}  <- expect ~241')
print(f'  Paux_thermal_MW= {d.get(\"Paux_thermal_MW\")}  <- expect ~52')
print(f'  Prad_tot_MW    = {d.get(\"Prad_tot_MW\")}  <- Ne should increase |Prad|')
print(f'  Palpha_MW      = {d.get(\"Palpha_MW\")}')
print(f'  q_perp_peak_MWm2= {d.get(\"q_perp_peak_MWm2\")}  <- NEW: outer target q_perp peak')
print(f'  q_par_peak_MWm2 = {d.get(\"q_par_peak_MWm2\")}  <- NEW: parallel heat flux')
print(f'  power_incident_MW= {d.get(\"power_incident_MW\")}  <- NEW: power to outer target')
print(f'  wetted_area_m2 = {d.get(\"wetted_area_m2\")}  <- NEW: wetted area')
print(f'  lambda_q_mm    = {d.get(\"lambda_q_mm\")}  <- NEW: SOL decay length')
print(f'  P_sol_to_target_MW= {d.get(\"P_sol_to_target_MW\")}  <- NEW: Psol to outer')
print(f'  divertor_model = {d.get(\"divertor_model\")}  <- expect slcoupled')
print(f'  ne_fraction    = {d.get(\"ne_fraction\")}  <- expect 0.02')
print(f'  delta_resolved = {d.get(\"delta_resolved\")}  <- expect -0.1')
print(f'  delta_source   = {d.get(\"delta_source\")}  <- expect requested_fallback')
print(f'  run_status     = {d.get(\"run_status\")}  <- expect OK')
"
echo ""
echo "=== Engine log: divertor events ==="
grep -E "divertor|impurities" /home/lamkuenai/run_div_dn0p10.log | head -15
