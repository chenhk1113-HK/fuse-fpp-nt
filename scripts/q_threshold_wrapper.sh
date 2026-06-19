#!/usr/bin/env bash
# Wrapper script for one Q-threshold FUSE run.
# Designed to be exec'd via setsid so it survives the parent shell exit.
set -e
PAUX_VAL=$1
OUTDIR_WIN=$2
LOG_WSL=$3

ENGINE=/home/lamkuenai/fuse_engine_v6d6o_clirefactor.jl
JULIA=/home/lamkuenai/.juliaup/bin/julia
PROJECT=/home/lamkuenai/.julia/environments/v1.12

cd /home/lamkuenai

RUN_TS=$(date -u +"%Y-%m-%dT%H:%MZ")
RUN_ID="qscan_${PAUX_VAL}MW_$(date +%Y%m%d_%H%M%S)"

ENGINE_TAG=v6d.6u-qthreshold \
COMMIT_SHA=TBD \
BUNDLE_VERSION=v1.3.0-dev \
RUN_ID="$RUN_ID" \
RUN_TIMESTAMP="$RUN_TS" \
exec $JULIA --startup-file=no --project=$PROJECT \
    $ENGINE \
    --machine FPP \
    --ip 8.0 \
    --b0 5.5 \
    --paux $PAUX_VAL \
    --delta -0.1 \
    --kappa 1.85 \
    --bulk-impurity Ne \
    --divertor-model slcoupled \
    --heat-spread 0.05 \
    --nt-h98 1.25 \
    --nt-h98-enabled 1 \
    --fast-init 1 \
    --output-dir "$OUTDIR_WIN" \
    > "$LOG_WSL" 2>&1
