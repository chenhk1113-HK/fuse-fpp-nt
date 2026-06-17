#!/bin/bash
# Sync the fixed engine to WSL, then smoke-test on δ=-0.1
WSL_ENGINE="/home/lamkuenai/fuse_engine.jl"
WIN_ENGINE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine.jl"

# Verify the new block is in the Windows file
echo "=== Verify fix in Windows file ==="
grep -A1 "requested_fallback" "$WIN_ENGINE" | head -8
echo ""

# Copy Windows -> WSL
echo "=== Sync Windows -> WSL ==="
cp -v "$WIN_ENGINE" "$WSL_ENGINE"
echo ""

# Verify it's in WSL file
echo "=== Verify fix in WSL file ==="
grep -A1 "requested_fallback" "$WSL_ENGINE" | head -8
echo ""

# Show file sizes match
echo "=== File sizes ==="
ls -la "$WIN_ENGINE" "$WSL_ENGINE"
