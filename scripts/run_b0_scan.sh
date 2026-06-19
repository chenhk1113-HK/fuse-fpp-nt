#!/usr/bin/env bash
# run_b0_scan.sh
# v6d.6s Phase 4 (v1.2.0): B-field sweep for FPP-NT H98 recovery curve.
# Sweeps B0 from 4.7T to 7.5T in 7 steps, holding Ip=8MA, Paux=90MW constant.
# Expected outcome: H98 increases with B per IPB98(y,2) ∝ B^0.15.
#
# Usage: bash /home/lamkuenai/run_b0_scan.sh
# Output: /home/lamkuenai/outputs/b0_scan/ and Windows mirror
set -e

# B-field values to scan (7 steps from 4.7T to 7.5T)
B0_VALUES=(4.7 5.0 5.5 6.0 6.5 7.0 7.5)

# FPP-NT baseline (matches v6d.6o / v6d.6s bundle)
MACHINE=FPP
IP=8.0
DELTA=-0.1
KAPPA=1.85
BULK_IMPURITY=Ne
DIVERTOR_MODEL=lengyel
HEAT_SPREAD=0.05
PAUX=90.0
NT_H98=1.25
NT_H98_ENABLED=1
FAST_INIT=0

# Output dirs
WSL_OUT=/home/lamkuenai/outputs/b0_scan
WIN_OUT=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/b0_scan

mkdir -p "$WSL_OUT" "$WIN_OUT"

ENGINE=/home/lamkuenai/fuse_engine_v6d6o_clirefactor.jl
JULIA=/home/lamkuenai/.juliaup/bin/julia
PROJECT=/home/lamkuenai/.julia/environments/v1.12

if [ ! -f "$ENGINE" ]; then
    echo "ERROR: engine not found at $ENGINE"
    exit 1
fi

echo "================================================================"
echo "FPP-NT B0 sweep: 7 values, $(date)"
echo "Engine: $ENGINE"
echo "Output (WSL): $WSL_OUT"
echo "Output (Win): $WIN_OUT"
echo "================================================================"

for B0 in "${B0_VALUES[@]}"; do
    B0_TAG=$(printf "%.1f" "$B0" | tr '.' '_')
    OUTDIR_WIN="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/b0_scan/b0_${B0_TAG}T"
    OUTDIR_WSL="/home/lamkuenai/outputs/b0_scan/b0_${B0_TAG}T"
    LOG_WSL="/home/lamkuenai/outputs/b0_scan/b0_${B0_TAG}T.log"

    mkdir -p "$OUTDIR_WSL" "$OUTDIR_WIN"

    echo ""
    echo "================================================================"
    echo "RUN $(date): B0 = $B0 T (target $OUTDIR_WSL)"
    echo "================================================================"

    cd /home/lamkuenai

    RUN_TS=$(date -u +"%Y-%m-%dT%H:%MZ")
    RUN_ID="b0_scan_${B0_TAG}T_$(date +%Y%m%d_%H%M%S)"

    ENGINE_TAG=v6d.6s-b0sweep \
    COMMIT_SHA=77a1dda-v6d6s \
    BUNDLE_VERSION=v1.2.0-dev \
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

    # Copy /tmp result into WSL per-run dir (see v6d.6r-scanfix)
    RESULT_SRC_WSL="/tmp/fuse_result.json"
    RESULT_BND_WSL="/tmp/fuse_bnd_diag.json"
    RESULT_PROF_WSL="/tmp/fuse_profiles.json"
    RESULT_PNG_WSL="/tmp/fuse_result_eq.png"
    RESULT_TXT_WSL="/tmp/fuse_result.txt"
    RESULT_NAME="ne0_v6d6o_clirefactor_result.json"
    RESULT_DST_WSL="$OUTDIR_WSL/$RESULT_NAME"

    [ -f "$RESULT_SRC_WSL" ] && cp "$RESULT_SRC_WSL" "$RESULT_DST_WSL"
    [ -f "$RESULT_BND_WSL" ] && cp "$RESULT_BND_WSL" "$OUTDIR_WSL/fuse_bnd_diag.json"
    [ -f "$RESULT_PROF_WSL" ] && cp "$RESULT_PROF_WSL" "$OUTDIR_WSL/fuse_profiles.json"
    [ -f "$RESULT_PNG_WSL" ] && cp "$RESULT_PNG_WSL" "$OUTDIR_WSL/fuse_result_eq.png"
    [ -f "$RESULT_TXT_WSL" ] && cp "$RESULT_TXT_WSL" "$OUTDIR_WSL/fuse_result.txt"

    # Copy WSL per-run files to Windows mirror
    for f in "$OUTDIR_WSL"/*.json "$OUTDIR_WSL"/*.txt "$OUTDIR_WSL"/*.png; do
        if [ -f "$f" ]; then
            cp "$f" "$OUTDIR_WIN/" 2>/dev/null || true
        fi
    done

    # Copy log to Windows
    cp $LOG_WSL $OUTDIR_WIN/b0_${B0_TAG}T.log

    # Show key result numbers
    if [ -f "$RESULT_DST_WSL" ]; then
        echo "  --- Quick result for B0=$B0 T ---"
        python3 -c "
import json
d = json.load(open('$RESULT_DST_WSL'))
print(f'    W_th    = {d.get(\"W_th_MJ\", \"N/A\"):.3f} MJ')
print(f'    Q       = {d.get(\"Q\", \"N/A\"):.3f}')
print(f'    H98     = {d.get(\"H98\", \"N/A\"):.4f}')
print(f'    B0      = {d.get(\"B0_T\", \"N/A\"):.4f} T')
print(f'    Te0     = {d.get(\"Te0_keV\", \"N/A\"):.3f} keV')
print(f'    q_perp  = {d.get(\"q_perp_peak_MWm2\", \"N/A\"):.2f} MW/m^2')
print(f'    f_GW    = {d.get(\"fGW\", \"N/A\"):.4f}')
print(f'    div_st  = {d.get(\"divertor_status\", \"N/A\")}')
print(f'    run_st  = {d.get(\"run_status\", \"N/A\")}')
" 2>/dev/null || echo "    (could not parse result JSON)"
    else
        echo "  WARNING: no result JSON found for this run"
    fi
done

echo ""
echo "================================================================"
echo "B0 sweep complete: $(date)"
echo "================================================================"

# Final: list all result JSONs
echo ""
echo "All result JSONs:"
ls -la $WSL_OUT/*/ne0_v6d6o_clirefactor_result.json 2>&1 | head -20