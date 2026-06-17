#!/bin/bash
echo "=== Sweep summary CSV ==="
cat /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/sweep_sweepT1_20260615.csv
echo ""
echo "=== Per-run result.json (key fields) ==="
for d in /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/2026*_FPP_b4.7_i8.0_dn*; do
  echo ""
  echo "--- $(basename $d) ---"
  cat "$d/fuse_result.json" | python3 -c "
import json, sys
d = json.load(sys.stdin)
print(f'  delta_resolved = {d.get(\"delta_resolved\")}')
print(f'  run_status     = {d.get(\"run_status\")}')
print(f'  run_mode       = {d.get(\"run_mode\")}')
print(f'  run_failure_cat= {d.get(\"run_failure_category\")!r}')
print(f'  Q              = {d.get(\"Q\")}')
print(f'  Te0/Ti0/ne0    = {d.get(\"Te0_keV\")} / {d.get(\"Ti0_keV\")} / {d.get(\"ne0\")}')
print(f'  Pfus/Paux/Pheat= {d.get(\"Pfus_MW\")} / {d.get(\"Paux_MW\")} / {d.get(\"Pheat_MW\")}')
print(f'  Pec_launched   = {d.get(\"Pec_launched_MW\")}')
print(f'  Paux_thermal   = {d.get(\"Paux_thermal_MW\")}')
print(f'  fGW            = {d.get(\"fGW\")}')
print(f'  q95            = {d.get(\"q95\")}')
print(f'  H98            = {d.get(\"H98\")}')
print(f'  ip_MA          = {d.get(\"ip_MA\")}')
print(f'  R0_m           = {d.get(\"R0_m\")}')
print(f'  B0_T           = {d.get(\"B0_T\")}')
print(f'  run_error_short= {d.get(\"run_error_short\")!r}')
print(f'  q_valid        = {d.get(\"q_valid\")}')
print(f'  paux_valid     = {d.get(\"paux_valid_for_q\")}')
"
done
echo ""
echo "=== Per-run run log tails (find QED / TEQUILA timing) ==="
for d in /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/2026*_FPP_b4.7_i8.0_dn*; do
  L=$(ls /home/lamkuenai/run_sweepT1_*.log 2>/dev/null | xargs -I {} grep -l "$(basename $d)" {} 2>/dev/null | head -1)
  if [ -z "$L" ]; then
    # fallback: find log by time heuristic - last matching
    L=$(ls -t /home/lamkuenai/run_sweepT1_*.log 2>/dev/null | head -4 | tail -1)
  fi
  echo "--- $(basename $d) ---"
  echo "(log: $(basename $L))"
  grep -E "actor FAILED|TEQUILA|QED|init: |total: |[0-9]+/5|complete \(final" "$L" 2>/dev/null | tail -10
  echo ""
done
