#!/bin/bash
# Lengyel v3 validation: 3 NT cases
# Acceptance: no NaN divertor fields, status=OK, n_targets=2, impurity != baseline
set -e
SUITE_DIR=/home/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_LENGYEL_V3
mkdir -p "$SUITE_DIR"
cd /home/lamkuenai/projects/fuse-sandbox-nt/code/server

run_case() {
    local label="$1"; shift
    local ne="$1"; shift
    local ar="$1"; shift
    local dmodel="lengyel"
    local outdir="$SUITE_DIR/$label"
    mkdir -p "$outdir"
    echo "=========================================="
    echo "[$(date +%H:%M:%S)] CASE: $label | ne=$ne | ar=$ar | model=$dmodel"
    echo "=========================================="
    python3 fuse_server.py \
        --ne-fraction "$ne" \
        --ar-fraction "$ar" \
        --divertor-model "$dmodel" \
        --outdir "$outdir" \
        2>&1 | tee "$outdir/launcher.log"
    echo "[$(date +%H:%M:%S)] CASE $label exit=$? -> $outdir/result.json"
}

# Case A: NT delta=-0.1, no impurity, Lengyel
run_case "L3_A_NT_unseeded" 0.0 0.0
# Case B: NT delta=-0.1, Ne 2%, Lengyel
run_case "L3_B_NT_Ne2pct" 0.02 0.0
# Case C: NT delta=-0.1, Ar 0.5%, Lengyel
run_case "L3_C_NT_Ar0p5pct" 0.0 0.005

echo "=========================================="
echo "[$(date +%H:%M:%S)] ALL 3 CASES DONE"
echo "=========================================="
ls -la "$SUITE_DIR"/
