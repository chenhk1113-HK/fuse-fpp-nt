#!/bin/bash
# Lengyel-based Ar sweep + PT reference.
# Bypasses the BoundaryPlasmaModels te_up/ne_up swap bug at
# SLCoupled_from_dd.jl:75. Uses the 2-point model instead, which is
# sufficient for radiation-saturation-curve questions.
set -e
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS=24
export OPENBLAS_NUM_THREADS=24
export MKL_NUM_THREADS=24
export OMP_NUM_THREADS=24
cd /home/lamkuenai

OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
RUNS=()

# --- Tier-2 Ar sweep at delta=-0.1, 3 fractions ---
for AR_PCT in 0.0 0.005 0.01; do
    TAG=$(echo "$AR_PCT" | tr '.' 'p')
    OUT="${OUT_BASE}/20260615_T2LENGYEL_FPP_b4.7_i8.0_dn0p10_ar${TAG}_lg"
    rm -rf "$OUT"
    mkdir -p "$OUT"

    echo "=== Lengyel Ar sweep: f_Ar=$AR_PCT ==="
    echo "=== OUT: $OUT ==="
    julia fuse_engine.jl \
        --machine FPP \
        --ip 8.0 --b0 4.7 --paux 90 --kappa 1.85 \
        --delta -0.1 --q95 3.5 --df 0.5 \
        --divertor-model lengyel \
        --ne-fraction 0.0 \
        --ar-fraction "$AR_PCT" \
        --output-dir "$OUT" 2>&1 | tail -5
    echo "=== Ar $AR_PCT done ==="
    RUNS+=("$OUT")
done

# --- Ne reference at delta=-0.1, 2% Ne, lengyel (for cross-comparison with slcoupled) ---
OUT_NE="${OUT_BASE}/20260615_T2LENGYEL_FPP_b4.7_i8.0_dn0p10_ne2pct_lg"
rm -rf "$OUT_NE"
mkdir -p "$OUT_NE"

echo "=== Lengyel Ne reference: f_Ne=0.02 ==="
echo "=== OUT: $OUT_NE ==="
julia fuse_engine.jl \
    --machine FPP \
    --ip 8.0 --b0 4.7 --paux 90 --kappa 1.85 \
    --delta -0.1 --q95 3.5 --df 0.5 \
    --divertor-model lengyel \
    --ne-fraction 0.02 \
    --ar-fraction 0.0 \
    --output-dir "$OUT_NE" 2>&1 | tail -5
echo "=== Ne 2% done ==="
RUNS+=("$OUT_NE")

# --- PT reference at delta=+0.3, 2% Ne, lengyel ---
OUT_PT="${OUT_BASE}/20260615_PT_FPP_b4.7_i8.0_dp0p30_ne2pct_lg"
rm -rf "$OUT_PT"
mkdir -p "$OUT_PT"

echo "=== Lengyel PT reference: delta=+0.3, 2% Ne ==="
echo "=== OUT: $OUT_PT ==="
julia fuse_engine.jl \
    --machine FPP \
    --ip 8.0 --b0 4.7 --paux 90 --kappa 1.85 \
    --delta 0.3 --q95 3.5 --df 0.5 \
    --divertor-model lengyel \
    --ne-fraction 0.02 \
    --ar-fraction 0.0 \
    --output-dir "$OUT_PT" 2>&1 | tail -5
echo "=== PT done ==="
RUNS+=("$OUT_PT")

echo
echo "===== TIER-2 LENGYEL + PT COMPLETE ====="
for r in "${RUNS[@]}"; do
    echo "  $r"
done
