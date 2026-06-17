#!/bin/bash
# NT v5 run — fixes the UndefVarError for `run_mode` in gather_result()
# that crashed v4. v4 had reached actor-done + 5% markers fine, but
# gather_result crashed on the run_mode global lookup because I
# removed the local run_mode computation when I moved the function
# definition above the fail-safe block.
#
# v5 fix: compute run_mode locally inside gather_result() from
# run_status, no global lookup.
#
# Expected: all 6 files on Windows side, fuse_result.json contains the
# full Q number (1088+ bytes) at step 100_done.

set -e

WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"

TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUT_BASE/${TS}_FPP_b7.0_i6.0_dn0p40_v5"
mkdir -p "$RUN_DIR"
echo "=== NT v5 run starting ==="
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
  > "$WSL_RUNTIME/run_nt_v5.log" 2>&1

RC=$?
echo ""
echo "=== NT v5 run finished (exit=$RC) ==="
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
tail -30 "$WSL_RUNTIME/run_nt_v5.log"
