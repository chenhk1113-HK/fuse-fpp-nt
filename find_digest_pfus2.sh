#!/bin/bash
echo "=== Find FUSE.digest source ==="
DIGEST=$(find /home/lamkuenai/.julia/packages/FUSE -name "digest.jl" 2>/dev/null | head -1)
echo "file: $DIGEST"
echo ""
echo "=== Pfusion in digest.jl ==="
grep -n -E "Pfusion|power_fusion|alpha|Qfusion|power_thermal|thermal_power|power_launched" "$DIGEST" 2>/dev/null | head -40
echo ""
echo "=== EFL: which function names are used ==="
grep -n "ExtractFunctionsLibrary\|EFL\[" "$DIGEST" 2>/dev/null | head -20
