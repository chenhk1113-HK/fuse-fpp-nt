#!/usr/bin/env bash
# run_v150_kappa.sh
# v6d.6x Phase: v1.5.0-c2 — H98 recovery via elongation (kappa) sweep.
# Holds (delta=-0.10, Ip=12, B=5.5T) fixed and varies kappa.
# v1.5.0-h98 refuted the NT-depth lever; this asks: does deeper elongation
# recover H98 >= 1.0?
#
# Sweep design:
#   kappa ∈ {1.65, 1.75, 1.85, 1.95, 2.05, 2.15}  (6 values)
#   kappa=1.85 is the v1.4.0 anchor (already in v1.5.0-h98 result JSONs,
#   but we re-run for bit-identical reproducibility check)
#   → 6 runs total
#   → ~12-15 min each (CPU contention with WIMpy) → ~75-90 min wall
#
# Why kappa: deeper elongation (higher κ) increases the plasma cross-section
# area and enables higher Ip at fixed B, often improving H98 via:
#   - Higher natural triangularity (Miller geometry)
#   - Increased bootstrap current fraction
#   - Higher β_N at fixed pressure
# Reference: ITER Physics Basis, WPTE 1999; Marinoni 2025 (NT confinement).
#
# Output: /home/lamkuenai/outputs/v150_kappa/
set -e

# Sweep axes (skip kappa=1.85 if you trust v1.4.0 — but we'll re-run for
# exact reproducibility with the same engine version)
KAPPA_VALUES=(1.65 1.75 1.85 1.95 2.05 2.15)

# FPP-NT baseline (matches v1.4.0 winning cell)
MACHINE=FPP
IP=12.0
B0_FIXED=5.5
DELTA=-0.10
BULK_IMPURITY=Ne
DIVERTOR_MODEL=slcoupled
HEAT_SPREAD=0.05
PAUX=90.0
NT_H98=1.25
NT_H98_ENABLED=1
FAST_INIT=1

# Output dirs
WSL_OUT=/home/lamkuenai/outputs/v150_kappa
WIN_OUT=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_kappa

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
echo "v1.5.0-c2: H98 recovery via kappa sweep at fixed (delta=-0.10, Ip=12, B=5.5T)"
echo "  kappa: ${KAPPA_VALUES[@]}"
echo "  Engine: $ENGINE"
echo "  Output (WSL): $WSL_OUT"
echo "  Output (Win): $WIN_OUT"
echo "================================================================"

N_TOTAL=${#KAPPA_VALUES[@]}
N_DONE=0
T0=$(date +%s)

for KAPPA in "${KAPPA_VALUES[@]}"; do
    N_DONE=$((N_DONE + 1))
    # Tag: k1_65, k1_75, ..., k2_15
    KAPPA_TAG=$(printf "%.2f" "$KAPPA" | tr '.' '_')
    RUN_TAG="k${KAPPA_TAG}_d-0_10_i${IP%.*}MA_b${B0_FIXED%.*}_${B0_FIXED#*.}T"
    OUTDIR_WIN="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_kappa/${RUN_TAG}"
    OUTDIR_WSL="/home/lamkuenai/outputs/v150_kappa/${RUN_TAG}"
    LOG_WSL="/home/lamkuenai/outputs/v150_kappa/${RUN_TAG}.log"

    mkdir -p "$OUTDIR_WSL" "$OUTDIR_WIN"

    echo ""
    echo "================================================================"
    echo "RUN $N_DONE/$N_TOTAL ($(date)): kappa=$KAPPA, delta=$DELTA, Ip=$IP, B=$B0_FIXED T"
    echo "  Target: $OUTDIR_WSL"
    echo "================================================================"

    cd /home/lamkuenai

    RUN_TS=$(date -u +"%Y-%m-%dT%H:%MZ")
    RUN_ID="v150c2_${RUN_TAG}_$(date +%Y%m%d_%H%M%S)"

    ENGINE_TAG=v6d.6x-c2 \
    COMMIT_SHA=TBD \
    BUNDLE_VERSION=v1.5.0-c2 \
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

    # Copy /tmp artifacts to per-run dir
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
print(f'  --- kappa=$KAPPA, delta=$DELTA, Ip=$IP MA, B=$B0_FIXED T ---')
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
echo "v1.5.0-c2 complete: $(date)"
echo "Total wall: $(( ($(date +%s) - T0) / 60 ))m $(( ($(date +%s) - T0) % 60 ))s"
echo "================================================================"

# List all result JSONs
echo ""
echo "All result JSONs:"
ls -la $WSL_OUT/*/fuse_result.json 2>&1 | head -20
