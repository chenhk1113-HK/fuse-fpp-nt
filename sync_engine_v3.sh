#!/bin/bash
WSL_ENGINE="/home/lamkuenai/fuse_engine.jl"
WIN_ENGINE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine.jl"

cp -v "$WIN_ENGINE" "$WSL_ENGINE"
echo ""
echo "=== File size ==="
ls -la "$WIN_ENGINE" "$WSL_ENGINE"
echo ""
echo "=== New divertor fields in WSL file ==="
grep -E "ActorDivertors|divertor_model|q_perp_peak_MWm2|impurities" "$WSL_ENGINE" | head -10
echo ""
echo "=== Parse check ==="
/home/lamkuenai/.juliaup/bin/julia /tmp/parse_check.jl
