#!/bin/bash
echo "=== P1 sweep CSV ==="
cat /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/sweep_sweepT1P1_20260615.csv 2>&1
echo ""
echo "=== Latest 3 result.json files ==="
for d in $(ls -td /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/2026*_P1 2>/dev/null | head -3); do
  bn=$(basename $d)
  echo ""
  echo "--- $bn ---"
  python3 -c "
import json
with open('$d/fuse_result.json') as f:
    d = json.load(f)
print(f'  Q={d.get(\"Q\")} Pfus={d.get(\"Pfus_MW\")} Paux={d.get(\"Paux_thermal_MW\")} Prad={d.get(\"Prad_tot_MW\")} q_valid={d.get(\"q_valid\")} status={d.get(\"run_status\")} mode={d.get(\"run_mode\")}')
"
done
