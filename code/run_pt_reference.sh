#!/bin/bash
# PT reference run at the same operating point as delta=-0.1 NT.
# Falsifies the "PT 5x NT Q" claim from the review.
set -e
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS=24
export OPENBLAS_NUM_THREADS=24
export MKL_NUM_THREADS=24
export OMP_NUM_THREADS=24
cd /home/lamkuenai

OUT="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_PT_FPP_b4.7_i8.0_dp0p30_sl"
rm -rf "$OUT"
mkdir -p "$OUT"

echo "=== PT reference: delta=+0.3 ==="
echo "=== OUT: $OUT ==="
julia fuse_engine.jl \
    --machine FPP \
    --ip 8.0 --b0 4.7 --paux 90 --kappa 1.85 \
    --delta 0.3 --q95 3.5 --df 0.5 \
    --divertor-model slcoupled \
    --ne-fraction 0.02 \
    --output-dir "$OUT" 2>&1 | tail -20

echo
echo "===== PT REFERENCE COMPLETE ====="
echo "  $OUT"
