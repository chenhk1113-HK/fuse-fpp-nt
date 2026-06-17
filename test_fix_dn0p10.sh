#!/bin/bash
# Smoke test of the fix on δ=-0.1
WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUT_BASE/${TS}_FPP_b4.7_i8.0_dn0p10_FIX"

mkdir -p "$RUN_DIR"
echo "=== Fix verification: δ=-0.1 ==="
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
  > "$WSL_RUNTIME/run_fix_test_dn0p10.log" 2>&1

RC=$?
echo ""
echo "=== Exit=$RC, ended at $(date '+%H:%M:%S') ==="
echo ""
echo "=== Result.json key fields ==="
python3 -c "
import json
with open('$RUN_DIR/fuse_result.json') as f:
    d = json.load(f)
print(f'  Q              = {d.get(\"Q\")}  <- should be ~4.64 if fix worked')
print(f'  Pfus_MW        = {d.get(\"Pfus_MW\")}  <- should be ~241')
print(f'  pfus_source    = {d.get(\"pfus_source\")}  <- should be five_x_palpha')
print(f'  q_valid        = {d.get(\"q_valid\")}  <- should be True')
print(f'  delta_resolved = {d.get(\"delta_resolved\")}  <- should be -0.1')
print(f'  delta_source   = {d.get(\"delta_source\")}  <- should be requested_fallback')
print(f'  delta_valid    = {d.get(\"delta_valid_for_q\")}  <- should be True')
print(f'  Paux_thermal   = {d.get(\"Paux_thermal_MW\")}  <- should be ~52')
print(f'  paux_source    = {d.get(\"paux_source\")}  <- should be core_sources_thermal')
print(f'  run_status     = {d.get(\"run_status\")}  <- should be OK')
"
echo ""
echo "=== Tail of log (last 25 lines) ==="
tail -25 "$WSL_RUNTIME/run_fix_test_dn0p10.log"
