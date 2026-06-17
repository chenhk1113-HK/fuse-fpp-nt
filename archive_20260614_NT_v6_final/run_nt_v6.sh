#!/bin/bash
# NT v6 run — the working operating point from 2026-06-13 test_nt.jl
# Inputs: B0=4.7T, ip=8.0MA, kappa=1.85, delta=-0.4, paux=90MW, H98=1.25
# This is the point where QED converged in test_nt.jl and test_nt3.jl
# (gave Q=3.83 and Q=7.5 respectively, see
#  /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/nt_runs/).
#
# Production-engine run (not a test script) so we get the full
# /tmp/fuse_result.json, /tmp/fuse_profiles.json, /tmp/fuse_bnd_diag.json
# pipeline. With all 3 engine bug fixes from v3/v4/v5 now in place:
#  - IMAS.plot() try/catch
#  - gather_result defined before fail-safe
#  - 100_done sentinel writes to fuse_sentinel.json (not clobber fuse_result.json)

set -e

WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"

TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUT_BASE/${TS}_FPP_b4.7_i8.0_dn0p40"
mkdir -p "$RUN_DIR"
echo "=== NT v6 run starting ==="
echo "  out dir: $RUN_DIR"
echo "  started: $(date '+%Y-%m-%d %H:%M:%S')"

"$WSL_RUNTIME/.juliaup/bin/julia" "$WSL_RUNTIME/fuse_engine.jl" \
  --machine FPP \
  --ip 8.0 \
  --b0 4.7 \
  --paux 90.0 \
  --kappa 1.85 \
  --delta -0.4 \
  --q95 3.5 \
  --df 0.5 \
  --nt-h98 1.25 \
  --nt-h98-enabled true \
  --output-dir "$RUN_DIR" \
  > "$WSL_RUNTIME/run_nt_v6.log" 2>&1

RC=$?
echo ""
echo "=== NT v6 run finished (exit=$RC) ==="
echo "  ended: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""
echo "=== Files in $RUN_DIR ==="
ls -la "$RUN_DIR/" | grep -v "^d"
echo ""
echo "=== Heartbeat ==="
cat "$RUN_DIR/fuse_engine.heartbeat" 2>/dev/null
echo ""
echo "=== Full result.json ==="
cat "$RUN_DIR/fuse_result.json" 2>/dev/null
echo ""
echo "=== bnd_diag ==="
cat "$RUN_DIR/fuse_bnd_diag.json" 2>/dev/null
echo ""
echo "=== Tail of run log ==="
tail -30 "$WSL_RUNTIME/run_nt_v6.log"
