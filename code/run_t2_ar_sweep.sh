#!/bin/bash
# Tier-2 Ar sweep: 3 fractions (0%, 0.5%, 1%) at delta=-0.1.
# Tests whether Ar is a stronger radiator than Ne, to find an impurity
# that can bring q_par_peak below 10 MW/m^2.
set -e
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS=24
export OPENBLAS_NUM_THREADS=24
export MKL_NUM_THREADS=24
export OMP_NUM_THREADS=24
cd /home/lamkuenai

OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
RUNS=()

for AR_PCT in 0.0 0.005 0.01; do
    TAG=$(echo "$AR_PCT" | tr '.' 'p')
    OUT="${OUT_BASE}/20260615_T2AR_FPP_b4.7_i8.0_dn0p10_ar${TAG}_sl"
    rm -rf "$OUT"
    mkdir -p "$OUT"

    echo "=== Ar sweep: f_Ar=$AR_PCT ==="
    echo "=== OUT: $OUT ==="
    julia fuse_engine.jl \
        --machine FPP \
        --ip 8.0 --b0 4.7 --paux 90 --kappa 1.85 \
        --delta -0.1 --q95 3.5 --df 0.5 \
        --divertor-model slcoupled \
        --ne-fraction 0.0 \
        --ar-fraction "$AR_PCT" \
        --output-dir "$OUT" 2>&1 | tail -8
    echo "=== Ar $AR_PCT done ==="
    RUNS+=("$OUT")
done

echo
echo "===== TIER-2 AR SWEEP COMPLETE ====="
for r in "${RUNS[@]}"; do
    echo "  $r"
done
