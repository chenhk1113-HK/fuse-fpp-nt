#!/bin/bash
echo "=== Julia still alive? ==="
ps aux 2>&1 | grep "fuse_engine.jl" | grep -v grep
echo ""
echo "=== Last 30 lines of fix test log ==="
tail -30 /home/lamkuenai/run_fix_test_dn0p10.log
echo ""
echo "=== Heartbeat ==="
cat /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_085155_FPP_b4.7_i8.0_dn0p10_FIX/fuse_engine.heartbeat 2>&1
echo ""
echo "=== Files in FIX run dir ==="
ls -la /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_085155_FPP_b4.7_i8.0_dn0p10_FIX/
