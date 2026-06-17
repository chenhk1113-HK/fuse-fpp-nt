#!/bin/bash
echo "=== δ=-0.1 fuse_result.txt (full digest) ==="
cat /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_074641_FPP_b4.7_i8.0_dn0p10/fuse_result.txt 2>&1
echo ""
echo ""
echo "=== δ=-0.1 profiles.json (head) ==="
head -c 1500 /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_074641_FPP_b4.7_i8.0_dn0p10/fuse_profiles.json 2>&1
echo ""
echo ""
echo "=== Compare profiles tail (edge region) ==="
python3 -c "
import json
for d in ['20260615_074641_FPP_b4.7_i8.0_dn0p10','20260615_080221_FPP_b4.7_i8.0_dn0p20','20260615_081809_FPP_b4.7_i8.0_dn0p30','20260615_083329_FPP_b4.7_i8.0_dn0p40']:
    p = f'/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/{d}/fuse_profiles.json'
    try:
        with open(p) as f:
            prof = json.load(f)
        Te = prof.get('Te_kev', [])
        ne = prof.get('ne_1e20', [])
        Ti = prof.get('Ti_kev', [])
        nrho = len(Te)
        print(f'{d}: Te0={Te[0]:.2f} Te_edge={Te[-1]:.4f} Ti0={Ti[0]:.2f if Ti else \"n/a\"} ne0={ne[0]:.3e} ne_edge={ne[-1]:.3e} N={nrho}')
    except Exception as e:
        print(f'{d}: ERROR {e}')
"
