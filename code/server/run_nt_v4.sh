#!/bin/bash
# NT v4 run — same parameters as v3, with the two bug fixes applied:
#   1. function gather_result() moved BEFORE the fail-safe try block
#      (fixes UndefVarError at line 478 in the v3 run)
#   2. write_sentinel("100_done") now writes to /tmp/fuse_sentinel.json
#      instead of clobbering /tmp/fuse_result.json (fixes Q-number loss
#      from the v3 run, where the 1088-byte gather_result JSON was
#      overwritten by the 189-byte 100_done sentinel)
#
# Expected: full Q number, Pfus, Paux, and all key numbers should be
# captured in /tmp/fuse_result.json AND mirrored to the Windows output
# dir. If anything crashes mid-digest, the fail-safe block at line ~660
# has already written the same JSON to /tmp/fuse_result.json, so we
# can't lose it.

set -e

WSL_RUNTIME="/home/lamkuenai"
OUT_BASE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"

TS=$(date +%Y%m%d_%H%M%S)
RUN_DIR="$OUT_BASE/${TS}_FPP_b7.0_i6.0_dn0p40_v4"
mkdir -p "$RUN_DIR"
echo "=== NT v4 run starting ==="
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
  > "$WSL_RUNTIME/run_nt_v4.log" 2>&1

RC=$?
echo ""
echo "=== NT v4 run finished (exit=$RC) ==="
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
tail -30 "$WSL_RUNTIME/run_nt_v4.log"
