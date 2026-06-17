#!/bin/bash
echo "=== v6 result.json (full) ==="
cat "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260614_214015_FPP_b4.7_i8.0_dn0p40/fuse_result.json"
echo ""
echo ""
echo "=== v6 heartbeat ==="
cat "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260614_214015_FPP_b4.7_i8.0_dn0p40/fuse_engine.heartbeat" 2>&1
echo ""
echo ""
echo "=== v6 bnd_diag ==="
cat "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260614_214015_FPP_b4.7_i8.0_dn0p40/fuse_bnd_diag.json" 2>&1
echo ""
echo ""
echo "=== v6 profiles (truncated) ==="
head -c 3000 "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260614_214015_FPP_b4.7_i8.0_dn0p40/fuse_profiles.json" 2>&1
