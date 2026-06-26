#!/usr/bin/env bash
# run_v140_design_matrix.sh
# v6d.6w Phase: v1.4.0 Design Matrix — Ip × B sweep.
# Holds everything else at the v1.3.0 sweet spot (B=5.5T, Paux=90, slcoupled,
# NT delta=-0.1, kappa=1.85, Ne bulk) and varies Ip and B.
# Goal: find the Ip × B operating point that recovers H98=1.25 (the
# Slendebroek 2026 target) and/or pushes Q toward 10.
#
# Sweep design:
#   Ip ∈ {8, 10, 12} MA   (3 values; FPP default is 8)
#   B  ∈ {4.7, 5.5, 6.5} T  (3 values; covers low / sweet / high)
#   → 9 runs total
#   → ~9-12 min each → 90-110 min wall
#
# Reference: v1.2.0 B-sweep at Ip=8 (lengyel) and v1.3.0 Paux-sweep at
# (Ip=8, B=5.5T, slcoupled) — the v1.4.0 runs add the Ip=10, Ip=12 columns
# and re-validate the Ip=8 row at slcoupled (v1.2.0 was lengyel).
#
# Usage: bash /home/lamkuenai/run_v140_design_matrix.sh
# Output: /home/lamkuenai/outputs/v140_design_matrix/ and Windows mirror
set -e

# Sweep axes
IP_VALUES=(8.0 10.0 12.0)
B0_VALUES=(4.7 5.5 6.5)

# FPP-NT baseline (matches v1.3.0 sweet spot)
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
WSL_OUT=/home/lamkuenai/outputs/v140_design_matrix
WIN_OUT=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v140_design_matrix

mkdir -p "$WSL_OUT" "$WIN_OUT"

# Use the patched v6d.6w engine (the canonical /home/lamkuenai/fuse_engine.jl
# which mirrors code/server/fuse_engine.jl on Windows).
ENGINE=/home/lamkuenai/fuse_engine.jl
JULIA=/home/lamkuenai/.juliaup/bin/julia
PROJECT=/home/lamkuenai/.julia/environments/v1.12

if [ ! -f "$ENGINE" ]; then
    echo "ERROR: engine not found at $ENGINE"
    echo "Sync first: wsl cp code/server/fuse_engine.jl WSL:/home/lamkuenai/fuse_engine.jl"
    exit 1
fi

echo "================================================================"
echo "v1.4.0 Design Matrix: Ip × B = $(( ${#IP_VALUES[@]} * ${#B0_VALUES[@]} )) runs, $(date)"
echo "Engine: $ENGINE"
echo "Output (WSL): $WSL_OUT"
echo "Output (Win): $WIN_OUT"
echo "================================================================"

N_TOTAL=$(( ${#IP_VALUES[@]} * ${#B0_VALUES[@]} ))
N_DONE=0
T0=$(date +%s)

for IP in "${IP_VALUES[@]}"; do
    for B0 in "${B0_VALUES[@]}"; do
        N_DONE=$((N_DONE + 1))
        IP_TAG=$(printf "%.0f" "$IP" | tr '.' '_')
        B0_TAG=$(printf "%.1f" "$B0" | tr '.' '_')
        RUN_TAG="i${IP_TAG}MA_b${B0_TAG}T"
        OUTDIR_WIN="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v140_design_matrix/${RUN_TAG}"
        OUTDIR_WSL="/home/lamkuenai/outputs/v140_design_matrix/${RUN_TAG}"
        LOG_WSL="/home/lamkuenai/outputs/v140_design_matrix/${RUN_TAG}.log"

        mkdir -p "$OUTDIR_WSL" "$OUTDIR_WIN"

        echo ""
        echo "================================================================"
        echo "RUN $N_DONE/$N_TOTAL ($(date)): Ip=$IP MA, B0=$B0 T (target $OUTDIR_WSL)"
        echo "================================================================"

        cd /home/lamkuenai

        RUN_TS=$(date -u +"%Y-%m-%dT%H:%MZ")
        RUN_ID="v140_${RUN_TAG}_$(date +%Y%m%d_%H%M%S)"

        ENGINE_TAG=v6d.6w-qperpfallback \
        COMMIT_SHA=TBD \
        BUNDLE_VERSION=v1.4.0-dev \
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
print(f'  --- Ip=$IP MA, B0=$B0 T ---')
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
done

echo ""
echo "================================================================"
echo "v1.4.0 design matrix complete: $(date)"
echo "Total wall: $(( ($(date +%s) - T0) / 60 ))m $(( ($(date +%s) - T0) % 60 ))s"
echo "================================================================"

# List all result JSONs
echo ""
echo "All result JSONs:"
ls -la $WSL_OUT/*/fuse_result.json 2>&1 | head -20
