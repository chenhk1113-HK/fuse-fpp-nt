#!/bin/bash
# Watcher for v6 run — polls every 60s for 18 minutes
RUN_DIR="/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs"
sleep 15
LATEST=$(ls -t "$RUN_DIR" | grep "FPP_b4.7_i8.0_dn0p40" | grep -v "_v" | head -1)
if [ -z "$LATEST" ]; then
  echo "ERROR: no v6 run dir found yet"
  exit 1
fi
echo "=== Watching $LATEST ==="
NT_DIR="$RUN_DIR/$LATEST"
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18; do
  sleep 60
  echo ""
  echo "=== T+$((i))min ==="
  cat "$NT_DIR/fuse_engine.heartbeat" 2>&1
  echo ""
  echo "Files:"
  ls -la "$NT_DIR/" 2>&1 | grep -v "^total\|^d"
done
echo ""
echo "=== Final state ==="
ls -la "$NT_DIR/" 2>&1
cat "$NT_DIR/fuse_engine.heartbeat" 2>&1
echo ""
echo "=== Full result.json ==="
cat "$NT_DIR/fuse_result.json" 2>&1
