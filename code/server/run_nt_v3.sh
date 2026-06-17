#!/bin/bash
# NT v3 run — same parameters as v2, but with the IMAS.plot() try/catch fix
# so the engine doesn't crash on the cross-section PNG when profiles_1d.r_outboard
# is missing (the NT-specific bug that killed v2 at 17:21).
#
# Now we should get all the way to gather_result() with a real Q number.

set -e

WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"

TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUT_BASE/${TS}_FPP_b7.0_i6.0_dn0p40_v3"
mkdir -p "$RUN_DIR"
echo "=== NT v3 run starting ==="
echo "  out dir: $RUN_DIR"
echo "  started: $(date '+%Y-%m-%d %H:%M:%S')"

"$WSL_RUNTIME/.juliaup/bin/julia" "$WSL_RUNTIME/fuse_engine.jl" \
  --machine FPP \
  --ip 6.0 \
  --b0 7.0 \
  --paux 60.0 \
  --kappa 1.85 \
  --delta -0.4 \
  --q95 3.5 \
  --df 0.5 \
  --nt-h98 1.25 \
  --nt-h98-enabled true \
  --output-dir "$RUN_DIR" \
  > "$WSL_RUNTIME/run_nt_v3.log" 2>&1

RC=$?
echo ""
echo "=== NT v3 run finished (exit=$RC) ==="
echo "  ended: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""
echo "=== Files in $RUN_DIR ==="
ls -la "$RUN_DIR/" | grep -v "^d"
echo ""
echo "=== Heartbeat ==="
cat "$RUN_DIR/fuse_engine.heartbeat" 2>/dev/null
echo ""
echo "=== result.json (truncated) ==="
head -c 800 "$RUN_DIR/fuse_result.json" 2>/dev/null
echo ""
echo "=== bnd_diag ==="
cat "$RUN_DIR/fuse_bnd_diag.json" 2>/dev/null
echo ""
echo "=== digest (first 2000 chars) ==="
head -c 2000 "$RUN_DIR/fuse_result.txt" 2>/dev/null
