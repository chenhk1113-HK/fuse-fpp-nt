#!/bin/bash
# Run v6d.6j tests + diagnostic against existing v4 result JSONs in v1.0.0
set -e
WSL=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt
JULIA=/home/lamkuenai/julia_bin

echo "=== test_wth_threshold.jl ==="
$JULIA --startup-file=no --project=/home/lamkuenai/.julia/environments/v1.12 \
    $WSL/tests/test_wth_threshold.jl $WSL/outputs/v1.0.0/outputs/ 2>&1 | head -20

echo
echo "=== test_q_perp_guard.sh ==="
bash $WSL/tests/test_q_perp_guard.sh $WSL/outputs/v1.0.0/outputs/ 2>&1 | head -30

echo
echo "=== test_h98_consistency.jl ==="
$JULIA --startup-file=no --project=/home/lamkuenai/.julia/environments/v1.12 \
    $WSL/tests/test_h98_consistency.jl $WSL/outputs/v1.0.0/outputs/ 2>&1 | head -30

echo
echo "=== test_v3_v4_e_balance_regression.jl ==="
$JULIA --startup-file=no --project=/home/lamkuenai/.julia/environments/v1.12 \
    $WSL/tests/test_v3_v4_e_balance_regression.jl $WSL/outputs/v1.0.0/outputs/ 2>&1 | head -30

echo
echo "=== diagnose_engine.jl (ne0 v4 result) ==="
$JULIA --startup-file=no --project=/home/lamkuenai/.julia/environments/v1.12 \
    $WSL/tests/diagnose_engine.jl $WSL/outputs/v1.0.0/outputs/ne0_v4_Ne_bulk_result.json 2>&1 | head -50