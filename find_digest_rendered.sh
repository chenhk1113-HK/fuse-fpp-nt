#!/bin/bash
echo "=== Find rendered digest.jl ==="
find /home/lamkuenai -name "digest.jl" 2>/dev/null
echo ""
echo "=== Search for Pfusion in all FUSE .jl files ==="
find /home/lamkuenai/.julia/packages/FUSE -name "*.jl" 2>/dev/null | xargs grep -l "Pfusion\|power_fusion" 2>/dev/null | head -10
echo ""
echo "=== Search for power_thermal alpha across all packages ==="
find /home/lamkuenai/.julia/packages -name "*.jl" 2>/dev/null | xargs grep -l "power_thermal" 2>/dev/null | xargs grep -l "alpha" 2>/dev/null | head -10
