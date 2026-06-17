#!/bin/bash
WSL_ENGINE="/home/lamkuenai/fuse_engine.jl"
WIN_ENGINE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine.jl"

echo "=== Sync Windows -> WSL ==="
cp -v "$WIN_ENGINE" "$WSL_ENGINE"
echo ""

echo "=== Verify new extraction in WSL file ==="
grep -E "bop_fusion_power|heating_current_drive_total|P_over_R0_MWm" "$WSL_ENGINE" | head -8
echo ""

echo "=== Parse-only check (julia --check-bounds=yes) ==="
"$WSL_ENGINE/../.juliaup/bin/julia" -e "
src = read(\"$WSL_ENGINE\", String)
try
    # Try to parse (Meta.parse the whole file)
    ex = Meta.parseall(src)
    println(\"  PARSE OK (\$(length(src)) bytes parsed)\")
catch e
    println(\"  PARSE FAILED: \$e\")
    exit(1)
end
"
echo ""

echo "=== File size match ==="
ls -la "$WIN_ENGINE" "$WSL_ENGINE"
