#!/bin/bash
# Launch ne0 v6d.6j smoke test as detached background process.
set -e
WSL=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt
ENGINE=$WSL/code/server/fuse_engine.jl
JULIA=/home/lamkuenai/julia_bin
LOGS=$WSL/outputs

mkdir -p /tmp/fuse_smoke_v6d6j

export ENGINE_TAG=v6d.6j-dev
export COMMIT_SHA=test123
export BUNDLE_VERSION=v1.0.0
export RUN_ID=smoke1
export RUN_TIMESTAMP=2026-06-18T22:20Z

nohup $JULIA --startup-file=no --project=/home/lamkuenai/.julia/environments/v1.12 \
    "$ENGINE" --machine FPP --ip 8.0 --b0 4.7 --paux 90.0 --kappa 1.85 \
    --delta -0.1 --q95 3.5 --df 0.5 --nt-h98 1.25 --nt-h98-enabled true \
    --divertor-model lengyel --ne-fraction 0.0 --ar-fraction 0.0 --heat-spread 0.05 \
    --bulk-impurity Ne --output-dir /tmp/fuse_smoke_v6d6j --fast-init true \
    > "$LOGS/v6d6j_smoke.log" 2>&1 &
PID=$!
disown $PID 2>/dev/null || true
echo "PID=$PID"
sleep 3
ps -ef | grep -E 'fuse_engine' | grep -v grep || echo "WARNING: process not found"