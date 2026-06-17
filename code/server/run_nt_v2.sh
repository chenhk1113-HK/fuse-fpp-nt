#!/bin/bash
# Re-run the NT case (delta=-0.4) at B0=7T, Ip=6MA, kappa=1.85, paux=60MW
# with the updated fuse_engine.jl (which now has the /tmp cleanup fix
# and the 5x Palpha fallback in gather_result)
#
# This is the second leg of the PT vs NT comparison matrix. The PT run
# (B0=7T, Ip=6MA, delta=+0.5) already completed with Q=5.21, Pfus=271MW
# (BOP). This NT run will give us the corresponding Q at delta=-0.4.

set -e

WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"

TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUT_BASE/${TS}_FPP_b7.0_i6.0_dn0p40_v2"
mkdir -p "$RUN_DIR"
echo "=== NT run starting ==="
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
  > "$WSL_RUNTIME/run_nt_v2.log" 2>&1

RC=$?
echo ""
echo "=== NT run finished (exit=$RC) ==="
echo "  ended: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""
echo "=== Files in $RUN_DIR ==="
ls -la "$RUN_DIR/" | grep -v "^d"
echo ""
echo "=== Heartbeat ==="
cat "$RUN_DIR/fuse_engine.heartbeat" 2>/dev/null
echo ""
echo "=== result.json (truncated to first 500 chars) ==="
head -c 500 "$RUN_DIR/fuse_result.json" 2>/dev/null
echo ""
echo "=== bnd_diag ==="
cat "$RUN_DIR/fuse_bnd_diag.json" 2>/dev/null
echo ""
echo "=== digest (first 2000 chars) ==="
head -c 2000 "$RUN_DIR/fuse_result.txt" 2>/dev/null
