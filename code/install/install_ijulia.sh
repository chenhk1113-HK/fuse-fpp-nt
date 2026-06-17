#!/bin/bash
set -e
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS=24
export OPENBLAS_NUM_THREADS=24

echo "=== Installing fusebot helper ==="
julia -e 'using FUSE; FUSE.install_fusebot()'
echo

echo "=== fusebot now on PATH ==="
which fusebot
echo

echo "=== Running fusebot install_IJulia ==="
echo "JULIA_NUM_THREADS=$JULIA_NUM_THREADS OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS"
fusebot install_IJulia
echo

echo "=== IJulia install done ==="
