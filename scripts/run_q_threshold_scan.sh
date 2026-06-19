#!/usr/bin/env bash
# run_q_threshold_scan.sh
# v6d.6u Phase 5 (v1.3.0): Q-threshold sweep at FPP-NT B=5.5T sweet spot.
# Sweeps Paux from 30 MW to 200 MW in 9 steps, holding B0=5.5T, Ip=8MA, slcoupled divertor.
# Expected outcome: Q crosses 10 at some Paux value (or we report honestly if it doesn't).
#
# Usage: bash /home/lamkuenai/run_q_threshold_scan.sh
# Output: /home/lamkuenai/outputs/q_threshold_scan/ and Windows mirror
set -e

# Paux values to scan (9 steps, finer around the Q=10 frontier)
PAUX_VALUES=(30 50 70 90 110 130 150 170 200)

# FPP-NT B=5.5T sweet spot (matches v1.2.0 finding)
MACHINE=FPP
IP=8.0
B0=5.5
DELTA=-0.1
KAPPA=1.85
BULK_IMPURITY=Ne
# slcoupled is FUSE default; we pass explicitly here for documentation/clarity.
# slcoupled avoids the FIELDS_MISSING bug we hit at B>=6.0T with lengyel.
DIVERTOR_MODEL=slcoupled
HEAT_SPREAD=0.05
NT_H98=1.25
NT_H98_ENABLED=1
FAST_INIT=1

# Output dirs
WSL_OUT=/home/lamkuenai/outputs/q_threshold_scan
WIN_OUT=/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/q_threshold_scan

mkdir -p "$WSL_OUT" "$WIN_OUT"

WRAPPER=/home/lamkuenai/q_threshold_wrapper.sh

if [ ! -f "$WRAPPER" ]; then
    echo "ERROR: wrapper not found at $WRAPPER"
    exit 1
fi

echo "================================================================"
echo "FPP-NT Q-threshold sweep at B=5.5T: ${#PAUX_VALUES[@]} values, $(date)"
echo "Engine: $(basename $WRAPPER)"
echo "Output (WSL): $WSL_OUT"
echo "Output (Win): $WIN_OUT"
echo "================================================================"

for PAUX in "${PAUX_VALUES[@]}"; do
    PAUX_TAG=$(printf "%.0f" "$PAUX")
    OUTDIR_WIN="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/q_threshold_scan/paux_${PAUX_TAG}MW"
    OUTDIR_WSL="/home/lamkuenai/outputs/q_threshold_scan/paux_${PAUX_TAG}MW"
    LOG_WSL="/home/lamkuenai/outputs/q_threshold_scan/paux_${PAUX_TAG}MW.log"

    mkdir -p "$OUTDIR_WSL" "$OUTDIR_WIN"

    echo ""
    echo "================================================================"
    echo "RUN $(date): Paux = $PAUX MW (target $OUTDIR_WSL)"
    echo "================================================================"

    # Use setsid to fully detach the julia process so it survives the parent shell.
    # Disowning alone doesn't work under wsl -e bash -lc — SIGHUPs the child.
    setsid bash "$WRAPPER" "$PAUX" "$OUTDIR_WIN" "$LOG_WSL" < /dev/null > /dev/null 2>&1 &
    WRAPPER_PID=$!
    echo "  Wrapper PID: $WRAPPER_PID"

    # Wait for julia to finish (poll the result file)
    echo "  Waiting for result file..."
    WAITED=0
    while [ ! -f "$LOG_WSL" ] || ! grep -qE "EXIT=|DONE|complete|RESULT_.*JSON|result.*written|Te0_keV|H98" "$LOG_WSL" 2>/dev/null; do
        if ! kill -0 $WRAPPER_PID 2>/dev/null && [ ! -f "$LOG_WSL" ]; then
            echo "  ERROR: wrapper $WRAPPER_PID died and no log produced"
            break
        fi
        sleep 30
        WAITED=$((WAITED + 30))
        # Cap wait at 25 minutes (1500s) per run — longest so far was 13 min
        if [ $WAITED -gt 1500 ]; then
            echo "  TIMEOUT after $WAITED seconds, killing wrapper $WRAPPER_PID"
            kill $WRAPPER_PID 2>/dev/null || true
            pkill -P $WRAPPER_PID 2>/dev/null || true
            break
        fi
    done

    # Wait for wrapper to exit fully
    wait $WRAPPER_PID 2>/dev/null || true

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
    [ -f "$LOG_WSL" ] && cp "$LOG_WSL" "$OUTDIR_WIN/paux_${PAUX_TAG}MW.log"

    # Show key result numbers
    if [ -f "$RESULT_DST_WSL" ]; then
        echo "  --- Quick result for Paux=$PAUX MW ---"
        python3 -c "
import json
d = json.load(open('$RESULT_DST_WSL'))
def f(k, w=8):
    v = d.get(k)
    if v is None: return 'N/A'.rjust(w)
    if isinstance(v, (int, float)): return f'{v:.3f}'.rjust(w)
    return str(v).rjust(w)
print(f'    P_aux    = {f(\"P_aux_MW\",10)} MW')
print(f'    W_th     = {f(\"W_th_MJ\")} MJ')
print(f'    Q        = {f(\"Q\")}')
print(f'    H98      = {f(\"H98\",9)}')
print(f'    B0       = {f(\"B0_T\")} T')
print(f'    Te0      = {f(\"Te0_keV\")} keV')
print(f'    q_perp   = {f(\"q_perp_peak_MWm2\")} MW/m^2')
print(f'    f_GW     = {f(\"fGW\")}')
print(f'    div_st   = {d.get(\"divertor_status\", \"N/A\")}')
print(f'    run_st   = {d.get(\"run_status\", \"N/A\")}')
" 2>/dev/null || echo "    (could not parse result JSON)"
    else
        echo "  WARNING: no result JSON found for this run"
    fi
done

echo ""
echo "================================================================"
echo "Q-threshold sweep complete: $(date)"
echo "================================================================"

# Final: list all result JSONs
echo ""
echo "All result JSONs:"
ls -la $WSL_OUT/*/ne0_v6d6o_clirefactor_result.json 2>&1 | head -20
