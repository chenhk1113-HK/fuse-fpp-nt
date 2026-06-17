#!/bin/bash
for d in \
  "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_T2AR_FPP_b4.7_i8.0_dn0p10_ar0p0_sl" \
  "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_T2AR_FPP_b4.7_i8.0_dn0p10_ar0p005_sl" \
  "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_T2AR_FPP_b4.7_i8.0_dn0p10_ar0p01_sl" \
  "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_PT_FPP_b4.7_i8.0_dp0p30_sl"; do
    echo "=== $d ==="
    ls -la "$d" 2>&1
    echo
done
