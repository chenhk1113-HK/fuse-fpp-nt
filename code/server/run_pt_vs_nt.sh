#!/bin/bash
# Sync the updated engine + server to WSL's runtime location, then run the
# PT vs NT comparison matrix at the converged parameters.
#
# This script:
#   1. Copies the Windows-mirror files (C:\Users\...\code\server\) to
#      WSL's /home/lamkuenai/ where the server actually runs.
#   2. Stops the running server (if any) and restarts it.
#   3. Runs two back-to-back engine calls:
#      - B0=7T, Ip=6MA, kappa=1.85, delta=+0.5 (PT baseline)
#      - B0=7T, Ip=6MA, kappa=1.85, delta=-0.4 (NT)
#   4. Saves results to /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/
#      which is the Windows-side dir. The --output-dir flag in fuse_engine.jl
#      also mirrors /tmp artifacts there every PROGRESS milestone, so results
#      survive even if WSL dies.
set -e

WIN_MIRROR="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server"
WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"

echo "=== 1. Sync engine + server to /home/lamkuenai/ ==="
cp -v "$WIN_MIRROR/fuse_engine.jl" "$WSL_RUNTIME/fuse_engine.jl"
cp -v "$WIN_MIRROR/fuse_server.py" "$WSL_RUNTIME/fuse_server.py"
echo

echo "=== 2. Stop any running server, restart ==="
pkill -f fuse_server.py || true
sleep 1
nohup python3 "$WSL_RUNTIME/fuse_server.py" > "$WSL_RUNTIME/server.log" 2>&1 &
SERVER_PID=$!
echo "Server started, PID=$SERVER_PID"
sleep 2
echo

echo "=== 3. Run the PT baseline (delta=+0.5) ==="
TS1=$(date +%Y%m%d_%H%M%S)
RUN_DIR1="$OUT_BASE/${TS1}_FPP_b7.0_i6.0_d0p50"
mkdir -p "$RUN_DIR1"
"$HOME/.juliaup/bin/julia" "$WSL_RUNTIME/fuse_engine.jl" \
  --machine FPP --ip 6.0 --b0 7.0 --paux 60.0 --kappa 1.85 \
  --delta 0.5 --q95 3.5 --df 0.5 \
  --nt-h98 1.25 --nt-h98-enabled true \
  --output-dir "$RUN_DIR1" \
  > "$WSL_RUNTIME/run_pt.log" 2>&1
echo "PT run done. Output: $RUN_DIR1"
ls -la "$RUN_DIR1/"
echo

echo "=== 4. Run the NT test (delta=-0.4) ==="
TS2=$(date +%Y%m%d_%H%M%S)
RUN_DIR2="$OUT_BASE/${TS2}_FPP_b7.0_i6.0_dn0p40"
mkdir -p "$RUN_DIR2"
"$HOME/.juliaup/bin/julia" "$WSL_RUNTIME/fuse_engine.jl" \
  --machine FPP --ip 6.0 --b0 7.0 --paux 60.0 --kappa 1.85 \
  --delta -0.4 --q95 3.5 --df 0.5 \
  --nt-h98 1.25 --nt-h98-enabled true \
  --output-dir "$RUN_DIR2" \
  > "$WSL_RUNTIME/run_nt.log" 2>&1
echo "NT run done. Output: $RUN_DIR2"
ls -la "$RUN_DIR2/"
echo

echo "=== 5. Compare ==="
PT_JSON="$RUN_DIR1/fuse_result.json"
NT_JSON="$RUN_DIR2/fuse_result.json"
if [ -f "$PT_JSON" ] && [ -f "$NT_JSON" ]; then
  python3 <<EOF
import json
pt = json.load(open("$PT_JSON"))
nt = json.load(open("$NT_JSON"))
print()
print("=" * 70)
print(f"{'Metric':<28}  {'PT (d=+0.5)':>14}  {'NT (d=-0.4)':>14}")
print("-" * 70)
def fmt(v):
    if v is None or (isinstance(v, float) and v != v): return "n/a"
    if isinstance(v, float): return f"{v:.3f}"
    return str(v)
for key in ['run_status', 'run_mode', 'Pfus_MW', 'pfus_source',
            'Paux_thermal_MW', 'paux_source', 'Pec_launched_MW',
            'Q', 'q_valid', 'delta_resolved', 'delta_source',
            'Te0_keV', 'Ti0_keV', 'ne0', 'R0_m', 'B0_T', 'ip_MA',
            'q95', 'H98', 'fGW', 'Pheat_MW']:
    print(f"{key:<28}  {fmt(pt.get(key)):>14}  {fmt(nt.get(key)):>14}")
print("=" * 70)
EOF
else
  echo "WARN: missing result.json in one or both runs"
  echo "  PT: $PT_JSON exists=$(test -f $PT_JSON && echo yes || echo no)"
  echo "  NT: $NT_JSON exists=$(test -f $NT_JSON && echo yes || echo no)"
fi
