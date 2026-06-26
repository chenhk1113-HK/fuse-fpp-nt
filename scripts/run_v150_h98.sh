#!/usr/bin/env bash
# run_v150_h98.sh
# v6d.6x Phase: v1.5.0-h98 — H98 recovery at the v1.4.0 winning cell, NT-only.
# Holds (Ip=12, B=5.5T) fixed and varies triangularity delta across the
# NT regime only (delta < 0). Goal: find the NT depth that recovers
# H98 >= 1.0 alongside Q >= 10.
#
# Sweep design:
#   delta ∈ {-0.5, -0.4, -0.3, -0.2, -0.15, -0.1, -0.05}  (7 values, all NT)
#   kappa = 1.85 fixed
#   → 7 runs total
#   → ~12-15 min each (CPU contention with WIMpy) → ~85-105 min wall
#
# Why NT-only (not NT vs PT):
# v1.5.0 is the FPP-NT development line. The NT vs PT comparison would
# dilute the NT focus; it's a separate question for a different phase.
# This sweep asks the right NT question: how deep does NT need to be
# for H98 >= 1.0 with Q >= 10?
#
# Reference points:
#   delta=-0.10 (v1.4.0 default)  → Q=11.71, H98=0.891  (just below 1.0)
#   delta=-0.05 (mildest NT)      → predicted Q~11, H98~0.85
#   delta=-0.50 (deepest NT)      → predicted Q? H98?
# Reference: NT literature (Slendebroek 2026, Marinoni 2025) predicts
# stronger NT → better H98. Sweep to verify.
#
# Output: /home/lamkuenai/outputs/v150_h98/
set -e

# Sweep axes — STRICTLY NT (delta < 0)
DELTA_VALUES=(-0.5 -0.4 -0.3 -0.2 -0.15 -0.1 -0.05)

# FPP-NT baseline (matches v1.4.0 winning cell + v1.5.0-qcap)
MACHINE=FPP
IP=12.0
B0_FIXED=5.5
KAPPA=1.85
BULK_IMPURITY=Ne
DIVERTOR_MODEL=slcoupled
HEAT_SPREAD=0.05
PAUX=90.0
NT_H98=1.25
NT_H98_ENABLED=1
FAST_INIT=1

# Output dirs
WSL_OUT=/home/lamkuenai/outputs/v150_h98
WIN_OUT=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_h98

# Clean stale output (from the killed PT-comparison attempt)
rm -rf "$WSL_OUT" "$WIN_OUT"
mkdir -p "$WSL_OUT" "$WIN_OUT"

# Use canonical engine
ENGINE=/home/lamkuenai/fuse_engine.jl
JULIA=/home/lamkuenai/.juliaup/bin/julia
PROJECT=/home/lamkuenai/.julia/environments/v1.12

if [ ! -f "$ENGINE" ]; then
    echo "ERROR: engine not found at $ENGINE"
    exit 1
fi

echo "================================================================"
echo "v1.5.0-h98: H98 recovery via NT-only delta sweep"
echo "  Ip=$IP, B=$B0_FIXED T fixed, kappa=$KAPPA fixed"
echo "  delta: ${DELTA_VALUES[@]}"
echo "  Engine: $ENGINE"
echo "  Output (WSL): $WSL_OUT"
echo "  Output (Win): $WIN_OUT"
echo "================================================================"

N_TOTAL=${#DELTA_VALUES[@]}
N_DONE=0
T0=$(date +%s)

for DELTA in "${DELTA_VALUES[@]}"; do
    N_DONE=$((N_DONE + 1))
    # Tag scheme: d-0_5, d-0_4, ..., d-0_05
    # Use sed-style replacement for clarity
    DELTA_TAG=$(printf "%.2f" "$DELTA" | tr '-' 'n' | tr '.' '_')
    RUN_TAG="d${DELTA_TAG}_i${IP%.*}MA_b${B0_FIXED%.*}_${B0_FIXED#*.}T"
    OUTDIR_WIN="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_h98/${RUN_TAG}"
    OUTDIR_WSL="/home/lamkuenai/outputs/v150_h98/${RUN_TAG}"
    LOG_WSL="/home/lamkuenai/outputs/v150_h98/${RUN_TAG}.log"

    mkdir -p "$OUTDIR_WSL" "$OUTDIR_WIN"

    echo ""
    echo "================================================================"
    echo "RUN $N_DONE/$N_TOTAL ($(date)): delta=$DELTA, Ip=$IP, B=$B0_FIXED T"
    echo "  Target: $OUTDIR_WSL"
    echo "================================================================"

    cd /home/lamkuenai

    RUN_TS=$(date -u +"%Y-%m-%dT%H:%MZ")
    RUN_ID="v150h98_${RUN_TAG}_$(date +%Y%m%d_%H%M%S)"

    ENGINE_TAG=v6d.6x-h98 \
    COMMIT_SHA=TBD \
    BUNDLE_VERSION=v1.5.0-h98 \
    RUN_ID="$RUN_ID" \
    RUN_TIMESTAMP="$RUN_TS" \
    $JULIA --startup-file=no --project=$PROJECT \
        $ENGINE \
        --machine $MACHINE \
        --ip $IP \
        --b0 $B0_FIXED \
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
    T_NOW=$(date +%s)
    ELAPSED=$((T_NOW - T0))
    echo "  Exit: $RC (cumulative wall: $((ELAPSED/60))m $((ELAPSED%60))s)"

    # Copy /tmp artifacts to per-run dir (v6d.6r-scanfix pattern)
    for src_name in fuse_result.json fuse_bnd_diag.json fuse_profiles.json fuse_result_eq.png fuse_result.txt; do
        [ -f "/tmp/$src_name" ] && cp "/tmp/$src_name" "$OUTDIR_WSL/$src_name"
    done
    # Mirror WSL per-run files to Windows
    for f in "$OUTDIR_WSL"/*.json "$OUTDIR_WSL"/*.txt "$OUTDIR_WSL"/*.png; do
        [ -f "$f" ] && cp "$f" "$OUTDIR_WIN/" 2>/dev/null || true
    done
    [ -f "$LOG_WSL" ] && cp "$LOG_WSL" "$OUTDIR_WIN/${RUN_TAG}.log"

    # Quick summary
    if [ -f "$OUTDIR_WSL/fuse_result.json" ]; then
        python3 -c "
import json
d = json.load(open('$OUTDIR_WSL/fuse_result.json'))
def f(k, w=8):
    v = d.get(k)
    if v is None: return 'N/A'.rjust(w)
    if isinstance(v, (int, float)): return f'{v:.3f}'.rjust(w)
    return str(v).rjust(w)
print(f'  --- delta=$DELTA, Ip=$IP MA, B=$B0_FIXED T ---')
print(f'    W_th      = {f(\"W_th_MJ\")} MJ')
print(f'    Q         = {f(\"Q\")}')
print(f'    H98       = {f(\"H98\", 9)}')
print(f'    Te0       = {f(\"Te0_keV\")} keV')
print(f'    Pfus      = {f(\"Pfus_MW\")} MW')
print(f'    q_perp    = {f(\"q_perp_peak_MWm2\")} MW/m^2  (source={d.get(\"q_perp_peak_source\", \"N/A\")})')
print(f'    f_GW      = {f(\"fGW\")}')
print(f'    div_st    = {d.get(\"divertor_status\", \"N/A\")}')
print(f'    run_st    = {d.get(\"run_status\", \"N/A\")}')
" 2>/dev/null || echo "    (could not parse result JSON)"
    else
        echo "  WARNING: no result JSON found for this run"
    fi
done

echo ""
echo "================================================================"
echo "v1.5.0-h98 complete: $(date)"
echo "Total wall: $(( ($(date +%s) - T0) / 60 ))m $(( ($(date +%s) - T0) % 60 ))s"
echo "================================================================"

# List all result JSONs
echo ""
echo "All result JSONs:"
ls -la $WSL_OUT/*/fuse_result.json 2>&1 | head -20
