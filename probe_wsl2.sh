#!/bin/bash
echo "=== /home/lamkuenai/ (filter for relevant) ==="
ls -la /home/lamkuenai/ 2>&1 | grep -E "fuse|run_nt|outputs" | head -30
echo ""
echo "=== WSL-side project structure ==="
find /home/lamkuenai -maxdepth 3 -name "fuse*" 2>/dev/null | head -20
echo ""
echo "=== NT v6 log (last 80 lines) ==="
tail -80 /home/lamkuenai/run_nt_v6.log
echo ""
echo "=== run_nt_v6.sh (WSL side, if it exists) ==="
ls -la /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/run_nt_v6.sh 2>&1
echo ""
echo "=== Windows outputs latest ==="
ls -lat /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/ 2>&1 | head -20
