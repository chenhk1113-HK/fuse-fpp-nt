#!/bin/bash
# Smoke test of the divertor field-path fix.
# Re-run the same case that previously gave NaN values.
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS=24
export OPENBLAS_NUM_THREADS=24
export MKL_NUM_THREADS=24
export OMP_NUM_THREADS=24
cd /home/lamkuenai

OUT="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_DIVFIX_FPP_b4.7_i8.0_dn0p10_ne2pct_sl"
rm -rf "$OUT"
mkdir -p "$OUT"

exec julia fuse_engine.jl \
    --machine FPP \
    --ip 8.0 --b0 4.7 --paux 90 --kappa 1.85 \
    --delta -0.1 --q95 3.5 --df 0.5 \
    --divertor-model slcoupled \
    --ne-fraction 0.02 \
    --output-dir "$OUT"
