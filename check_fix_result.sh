#!/bin/bash
echo "=== FIX test result.json (full) ==="
cat /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_085155_FPP_b4.7_i8.0_dn0p10_FIX/fuse_result.json
echo ""
echo ""
echo "=== Parse key fields ==="
python3 -c "
import json
with open('/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_085155_FPP_b4.7_i8.0_dn0p10_FIX/fuse_result.json') as f:
    d = json.load(f)
print(f'  Q              = {d.get(\"Q\")}  <- expect ~4.64 if fix worked')
print(f'  q_valid        = {d.get(\"q_valid\")}  <- expect True')
print(f'  Pfus_MW        = {d.get(\"Pfus_MW\")}  <- expect ~241')
print(f'  pfus_source    = {d.get(\"pfus_source\")}  <- expect five_x_palpha')
print(f'  pfus_valid     = {d.get(\"pfus_valid_for_q\")}  <- expect True')
print(f'  Paux_thermal_MW= {d.get(\"Paux_thermal_MW\")}  <- expect ~52')
print(f'  paux_source    = {d.get(\"paux_source\")}')
print(f'  delta_resolved = {d.get(\"delta_resolved\")}  <- expect -0.1')
print(f'  delta_source   = {d.get(\"delta_source\")}  <- expect requested_fallback')
print(f'  delta_valid    = {d.get(\"delta_valid_for_q\")}  <- expect True')
print(f'  run_status     = {d.get(\"run_status\")}')
print(f'  run_mode       = {d.get(\"run_mode\")}')
"
