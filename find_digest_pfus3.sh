#!/bin/bash
echo "=== FUSE package root ==="
ls -la /home/lamkuenai/.julia/packages/FUSE/ 2>&1
echo ""
echo "=== All FUSE .jl files (top 10) ==="
find /home/lamkuenai/.julia/packages/FUSE -name "*.jl" 2>/dev/null | head -10
echo ""
echo "=== Find any file with 'digest' in name ==="
find /home/lamkuenai/.julia/packages -iname "*digest*" 2>/dev/null
echo ""
echo "=== Find any file mentioning 'power_thermal.*alpha' ==="
find /home/lamkuenai/.julia/packages -name "*.jl" 2>/dev/null | xargs grep -l "power_thermal.*alpha" 2>/dev/null | head -5
echo ""
echo "=== IMAS extract library entry points ==="
find /home/lamkuenai/.julia/packages/IMAS -name "*.jl" 2>/dev/null | xargs grep -l "ExtractFunctionsLibrary" 2>/dev/null | head -5
