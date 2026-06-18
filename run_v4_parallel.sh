#!/bin/bash
# Launch ne2p + ar0p5 v4 (Ne bulk) runs in parallel as detached background processes.
# Run this script inside WSL; it self-exits so the caller returns immediately.
set -e

WSL=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt
ENGINE=$WSL/code/server/fuse_engine.jl
JULIA=/home/lamkuenai/julia_bin
LOGS=$WSL/outputs

mkdir -p /tmp/fuse_ne2p_v4 /tmp/fuse_ar0p5_v4

# --- ne2p (Ne 2%) ---
nohup $JULIA --startup-file=no --project=/home/lamkuenai/.julia/environments/v1.12 \
    "$ENGINE" --machine FPP --ip 8.0 --b0 4.7 --paux 90.0 --kappa 1.85 \
    --delta -0.1 --q95 3.5 --df 0.5 --nt-h98 1.25 --nt-h98-enabled true \
    --divertor-model lengyel --ne-fraction 0.02 --ar-fraction 0.0 --heat-spread 0.05 \
    --bulk-impurity Ne --output-dir /tmp/fuse_ne2p_v4 --fast-init true \
    > "$LOGS/ne2p_v4_Ne_bulk.log" 2>&1 &
NE2P_PID=$!
disown $NE2P_PID 2>/dev/null || true
echo "ne2p_pid=$NE2P_PID"

# --- ar0p5 (Ar 0.5%) ---
nohup $JULIA --startup-file=no --project=/home/lamkuenai/.julia/environments/v1.12 \
    "$ENGINE" --machine FPP --ip 8.0 --b0 4.7 --paux 90.0 --kappa 1.85 \
    --delta -0.1 --q95 3.5 --df 0.5 --nt-h98 1.25 --nt-h98-enabled true \
    --divertor-model lengyel --ne-fraction 0.0 --ar-fraction 0.005 --heat-spread 0.05 \
    --bulk-impurity Ne --output-dir /tmp/fuse_ar0p5_v4 --fast-init true \
    > "$LOGS/ar0p5_v4_Ne_bulk.log" 2>&1 &
AR0P5_PID=$!
disown $AR0P5_PID 2>/dev/null || true
echo "ar0p5_pid=$AR0P5_PID"

# Give them 3s to actually spawn
sleep 3
ps -ef | grep -E "fuse_engine" | grep -v grep || echo "WARNING: no fuse_engine processes found yet"