#!/bin/bash
echo "=== Julia processes ==="
ps aux 2>&1 | grep -E "julia|fuse_engine" | grep -v grep | head -3
echo ""
echo "=== Divertor test log ==="
tail -20 /home/lamkuenai/run_div_dn0p10.log 2>&1
echo ""
echo "=== Latest outputs ==="
LATEST=$(ls -td /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/2026*_DIV 2>/dev/null | head -1)
echo "dir: $LATEST"
ls -la "$LATEST" 2>/dev/null
echo ""
echo "=== Heartbeat ==="
cat "$LATEST/fuse_engine.heartbeat" 2>/dev/null
