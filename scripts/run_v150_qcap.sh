#!/usr/bin/env bash
# run_v150_qcap.sh
# v6d.6x Phase: v1.5.0-qcap — Ip extension beyond v1.4.0.
# Holds B=5.5T (the v1.4.0 winning B), everything else at v1.3.0 sweet spot,
# and extends Ip ∈ {13, 14, 15} MA to find the Q-max cap.
#
# Sweep design:
#   Ip ∈ {13, 14, 15} MA    (3 values; v1.4.0 topped at 12 MA with Q=11.71)
#   B  = 5.5 T fixed         (the v1.4.0 winning B value)
#   → 3 runs total
#   → ~12-15 min each (slower than v1.4.0 due to CPU contention with WIMpy) → ~40-50 min wall
#
# Reference: v1.4.0 design matrix at (Ip=12, B=5.5T) → Q=11.71, Pfus=608 MW.
# v1.5.0-qcap asks: does Q plateau or continue rising at Ip > 12?
#
# Output: /home/lamkuenai/outputs/v150_qcap/
set -e

# Sweep axes
IP_VALUES=(13.0 14.0 15.0)
B0_FIXED=5.5

# FPP-NT baseline (matches v1.3.0 sweet spot + v1.4.0 winning cell)
MACHINE=FPP
DELTA=-0.1
KAPPA=1.85
BULK_IMPURITY=Ne
DIVERTOR_MODEL=slcoupled
HEAT_SPREAD=0.05
PAUX=90.0
NT_H98=1.25
NT_H98_ENABLED=1
FAST_INIT=1

# Output dirs
WSL_OUT=/home/lamkuenai/outputs/v150_qcap
WIN_OUT=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_qcap

mkdir -p "$WSL_OUT" "$WIN_OUT"

# Use canonical engine (no q_perp fallback — that was reverted in v6d.6w post-mortem)
ENGINE=/home/lamkuenai/fuse_engine.jl
JULIA=/home/lamkuenai/.juliaup/bin/julia
PROJECT=/home/lamkuenai/.julia/environments/v1.12

if [ ! -f "$ENGINE" ]; then
    echo "ERROR: engine not found at $ENGINE"
    echo "Sync first: wsl cp code/server/fuse_engine.jl WSL:/home/lamkuenai/fuse_engine.jl"
    exit 1
fi

echo "================================================================"
echo "v1.5.0-qcap: Ip extension, B=$B0_FIXED T fixed, $(date)"
echo "Engine: $ENGINE"
echo "Output (WSL): $WSL_OUT"
echo "Output (Win): $WIN_OUT"
echo "================================================================"

N_TOTAL=${#IP_VALUES[@]}
N_DONE=0
T0=$(date +%s)

for IP in "${IP_VALUES[@]}"; do
    N_DONE=$((N_DONE + 1))
    IP_TAG=$(printf "%.0f" "$IP" | tr '.' '_')
    B0_TAG=$(printf "%.1f" "$B0_FIXED" | tr '.' '_')
    RUN_TAG="i${IP_TAG}MA_b${B0_TAG}T"
    OUTDIR_WIN="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_qcap/${RUN_TAG}"
    OUTDIR_WSL="/home/lamkuenai/outputs/v150_qcap/${RUN_TAG}"
    LOG_WSL="/home/lamkuenai/outputs/v150_qcap/${RUN_TAG}.log"

    mkdir -p "$OUTDIR_WSL" "$OUTDIR_WIN"

    echo ""
    echo "================================================================"
    echo "RUN $N_DONE/$N_TOTAL ($(date)): Ip=$IP MA, B0=$B0_FIXED T (target $OUTDIR_WSL)"
    echo "================================================================"

    cd /home/lamkuenai

    RUN_TS=$(date -u +"%Y-%m-%dT%H:%MZ")
    RUN_ID="v150qcap_${RUN_TAG}_$(date +%Y%m%d_%H%M%S)"

    ENGINE_TAG=v6d.6x-qcap \
    COMMIT_SHA=TBD \
    BUNDLE_VERSION=v1.5.0-qcap \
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
print(f'  --- Ip=$IP MA, B0=$B0_FIXED T ---')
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
echo "v1.5.0-qcap complete: $(date)"
echo "Total wall: $(( ($(date +%s) - T0) / 60 ))m $(( ($(date +%s) - T0) % 60 ))s"
echo "================================================================"

# List all result JSONs
echo ""
echo "All result JSONs:"
ls -la $WSL_OUT/*/fuse_result.json 2>&1 | head -20
