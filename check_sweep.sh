#!/bin/bash
echo "=== ps aux (julia + sweep + watch) ==="
ps aux 2>&1 | grep -E "julia|run_nt_sweep|sweep_T1_watch" | grep -v grep
echo ""
echo "=== /home/lamkuenai/run_sweepT1_*.log (latest first) ==="
ls -lat /home/lamkuenai/run_sweepT1_*.log 2>&1
echo ""
echo "=== /home/lamkuenai/sweep_T1_watch.log tail ==="
tail -30 /home/lamkuenai/sweep_T1_watch.log 2>&1
echo ""
echo "=== Windows sweep outputs ==="
ls -lat /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/2026*_FPP_b4.7_i8.0_dn* 2>/dev/null | head -8
echo ""
echo "=== Sweep summary CSV (if any) ==="
ls -la /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/sweep_*.csv 2>&1
echo ""
echo "=== /home/lamkuenai latest run_sweepT1 log content (head) ==="
LATEST=$(ls -t /home/lamkuenai/run_sweepT1_*.log 2>/dev/null | head -1)
if [ -n "$LATEST" ]; then
  echo "FILE: $LATEST"
  head -40 "$LATEST"
fi
