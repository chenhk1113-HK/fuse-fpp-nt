#!/bin/bash
# Re-run gather_result on the saved divertor data to see what's there
# But the run already completed. Let me check the bnd_diag or other intermediate files
echo "=== Files in DIV run dir ==="
ls -la /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_105755_FPP_b4.7_i8.0_dn0p10_DIV/
echo ""
echo "=== fdiag / diagnostics file? ==="
ls /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_105755_FPP_b4.7_i8.0_dn0p10_DIV/fuse_bnd_diag_with_meta.json
cat /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_105755_FPP_b4.7_i8.0_dn0p10_DIV/fuse_bnd_diag_with_meta.json
echo ""
echo "=== Look for divertor output in log ==="
grep -A2 "divertor" /home/lamkuenai/run_div_dn0p10.log
