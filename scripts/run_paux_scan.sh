#!/usr/bin/env bash
# run_paux_scan.sh
# v6d.6o Phase 2: Paux scan for FPP-NT H98 recovery curve.
# Sweeps Paux from 60 MW to 200 MW in 12 steps, all other params held at
# FPP-NT baseline. Each run takes ~12 min wall; total ~2.5 hours.
#
# Usage: bash scripts/run_paux_scan.sh
# Output: writes run log to outputs/paux_scan/ in BOTH WSL and Windows mirror
set -e

# Paux values to scan (12 steps from 60 to 200 MW)
PAUX_VALUES=(60 73 86 100 113 127 140 153 167 180 193 200)

# FPP-NT baseline (matches v6d.6m smoke)
MACHINE=FPP
IP=8.0
B0=4.7
DELTA=-0.1
KAPPA=1.85
BULK_IMPURITY=Ne
DIVERTOR_MODEL=lengyel
HEAT_SPREAD=0.05
NT_H98=1.25
NT_H98_ENABLED=1
FAST_INIT=0

# Output dirs
WSL_OUT=/home/lamkuenai/outputs/paux_scan
WIN_OUT=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/paux_scan

mkdir -p "$WSL_OUT" "$WIN_OUT"

ENGINE=/home/lamkuenai/fuse_engine_v6d6o_clirefactor.jl
JULIA=/home/lamkuenai/.juliaup/bin/julia
PROJECT=/home/lamkuenai/.julia/environments/v1.12

if [ ! -f "$ENGINE" ]; then
    echo "ERROR: engine not found at $ENGINE"
    echo "Sync the v6d.6o engine to WSL first: wsl cp code/server/fuse_engine.jl WSL:/home/lamkuenai/fuse_engine_v6d6o_clirefactor.jl"
    exit 1
fi

echo "================================================================"
echo "FPP-NT Paux scan: 12 values, $(date)"
echo "Engine: $ENGINE"
echo "Output (WSL): $WSL_OUT"
echo "Output (Win): $WIN_OUT"
echo "================================================================"

for PAUX in "${PAUX_VALUES[@]}"; do
    PAUX_INT=$(printf "%.0f" "$PAUX")
    OUTDIR_WIN="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/paux_scan/paux_${PAUX_INT}MW"
    OUTDIR_WSL="/home/lamkuenai/outputs/paux_scan/paux_${PAUX_INT}MW"
    LOG_WSL="/home/lamkuenai/outputs/paux_scan/paux_${PAUX_INT}MW.log"
    LOG_WIN="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/paux_scan/paux_${PAUX_INT}MW.log"

    mkdir -p "$OUTDIR_WSL" "$OUTDIR_WIN"

    echo ""
    echo "================================================================"
    echo "RUN $(date): Paux = $PAUX MW (target $OUTDIR_WSL)"
    echo "================================================================"

    cd /home/lamkuenai

    RUN_TS=$(date -u +"%Y-%m-%dT%H:%MZ")
    RUN_ID="paux_scan_${PAUX_INT}MW_$(date +%Y%m%d_%H%M%S)"

    ENGINE_TAG=v6d.6o-clirefactor \
    COMMIT_SHA=b830761-v6d6o \
    BUNDLE_VERSION=v1.1.0-dev \
    RUN_ID="$RUN_ID" \
    RUN_TIMESTAMP="$RUN_TS" \
    $JULIA --startup-file=no --project=$PROJECT \
        $ENGINE \
        --machine $MACHINE \
        --ip $IP \
        --b0 $B0 \
        --paux $PAUX \
        --delta $DELTA \
        --kappa $KAPPA \
        --bulk-impurity $BULK_IMPURITY \
        --divertor-model $DIVERTOR_MODEL \
        --heat-spread $HEAT_SPREAD \
        --nt-h98 $NT_H98 \
        --nt-h98-enabled $NT_H98_ENABLED \
        --fast-init $FAST_INIT \
        --output-dir $OUTDIR_WIN \
        > $LOG_WSL 2>&1

    RC=$?
    echo "  Exit: $RC (run took $SECONDS seconds)"

    # Copy log to Windows
    cp $LOG_WSL $LOG_WIN

    # Copy result JSONs to Windows
    for f in $OUTDIR_WSL/*.json; do
        if [ -f "$f" ]; then
            cp $f $OUTDIR_WIN/
        fi
    done

    # Show key result numbers
    if [ -f "$OUTDIR_WSL/ne0_v6d6o_clirefactor_result.json" ]; then
        echo "  --- Quick result for Paux=$PAUX ---"
        python3 -c "
import json
d = json.load(open('$OUTDIR_WSL/ne0_v6d6o_clirefactor_result.json'))
print(f'    W_th    = {d.get(\"W_th_MJ\", \"N/A\"):.3f} MJ')
print(f'    Q       = {d.get(\"Q\", \"N/A\"):.3f}')
print(f'    H98     = {d.get(\"H98\", \"N/A\"):.4f}')
print(f'    f_GW    = {d.get(\"fGW\", \"N/A\"):.4f}')
print(f'    q_perp  = {d.get(\"q_perp_peak_MWm2\", \"N/A\"):.2f} MW/m^2')
print(f'    P/R0    = {d.get(\"PB_over_R0\", \"N/A\"):.2f} MW/m')
print(f'    div_st  = {d.get(\"divertor_status\", \"N/A\")}')
print(f'    run_st  = {d.get(\"run_status\", \"N/A\")}')
" 2>/dev/null || echo "    (could not parse result JSON)"
    else
        echo "  WARNING: no result JSON found for this run"
    fi
done

echo ""
echo "================================================================"
echo "Paux scan complete: $(date)"
echo "================================================================"

# Final: list all result JSONs
echo ""
echo "All result JSONs:"
ls -la $WSL_OUT/*/ne0_v6d6o_clirefactor_result.json 2>&1 | head -20
