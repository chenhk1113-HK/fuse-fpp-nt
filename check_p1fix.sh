#!/bin/bash
echo "=== P1 fix smoke test status ==="
echo "--- last 15 events from log ---"
tail -15 /home/lamkuenai/run_p1fix_dn0p10.log
echo ""
echo "--- julia still alive? ---"
ps aux 2>&1 | grep "fuse_engine.jl" | grep -v grep | head -1
echo ""
echo "--- latest output dir contents ---"
LATEST=$(ls -td /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/2026*_P1FIX 2>/dev/null | head -1)
if [ -n "$LATEST" ]; then
  echo "dir: $LATEST"
  ls -la "$LATEST"
  echo ""
  echo "--- heartbeat ---"
  cat "$LATEST/fuse_engine.heartbeat" 2>&1
fi
