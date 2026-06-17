#!/bin/bash
echo "=== Fix test progress ==="
echo ""
echo "--- latest 5 events from fix log ---"
tail -10 /home/lamkuenai/run_fix_test_dn0p10.log 2>&1
echo ""
echo "--- latest output dir contents ---"
LATEST=$(ls -td /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/2026*_FIX 2>/dev/null | head -1)
echo "dir: $LATEST"
ls -la "$LATEST" 2>&1
echo ""
echo "--- heartbeat ---"
cat "$LATEST/fuse_engine.heartbeat" 2>&1
echo ""
echo "--- julia still running? ---"
ps aux 2>&1 | grep "fuse_engine.jl" | grep -v grep | head -1
