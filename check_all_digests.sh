#!/bin/bash
echo "=== Pfusion/Qfusion from each digest ==="
for d in /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_*_FPP_b4.7_i8.0_dn*; do
  bn=$(basename $d)
  echo ""
  echo "--- $bn ---"
  grep -E "Pfusion|Qfusion|Pα|Pec|Pheat|Paux_tot|fGW|q95|R0|Te0|Ti0|Volume|βn_MHD" "$d/fuse_result.txt" 2>&1 | head -20
done

echo ""
echo "=== Profile comparison (fixed) ==="
python3 << 'PYEOF'
import json
runs = [
  ('dn0p10', '20260615_074641_FPP_b4.7_i8.0_dn0p10'),
  ('dn0p20', '20260615_080221_FPP_b4.7_i8.0_dn0p20'),
  ('dn0p30', '20260615_081809_FPP_b4.7_i8.0_dn0p30'),
  ('dn0p40', '20260615_083329_FPP_b4.7_i8.0_dn0p40'),
]
print(f'{"config":<8} {"Te0":>7} {"Te_edge":>9} {"Ti0":>7} {"ne0":>10} {"ne_edge":>10} {"N_rho":>6}')
for label, d in runs:
    p = f'/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/{d}/fuse_profiles.json'
    try:
        with open(p) as f:
            prof = json.load(f)
        Te = prof.get('Te_kev', [])
        ne = prof.get('ne_1e20', [])
        Ti = prof.get('Ti_kev', [])
        nrho = len(Te)
        if Ti:
            print(f'{label:<8} {Te[0]:7.2f} {Te[-1]:9.4f} {Ti[0]:7.2f} {ne[0]:10.3e} {ne[-1]:10.3e} {nrho:6d}')
        else:
            print(f'{label:<8} {Te[0]:7.2f} {Te[-1]:9.4f} {"-":>7} {ne[0]:10.3e} {ne[-1]:10.3e} {nrho:6d}')
    except Exception as e:
        print(f'{label:<8} ERROR: {e}')
PYEOF
