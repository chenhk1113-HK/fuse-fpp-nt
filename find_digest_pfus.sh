#!/bin/bash
echo "=== FUSE.digest() source location ==="
find /home/lamkuenai/.julia/packages/FUSE -name "digest*.jl" 2>/dev/null | head -5
echo ""
echo "=== Look for Pfusion / power_fusion / alpha power in digest ==="
D=$(find /home/lamkuenai/.julia/packages/FUSE -name "digest.jl" 2>/dev/null | head -1)
if [ -n "$D" ]; then
  echo "Digest file: $D"
  grep -n -E "Pfusion|power_fusion|alpha|Qfusion|power_thermal" "$D" | head -30
fi
echo ""
echo "=== Look in IMAS extract functions ==="
find /home/lamkuenai/.julia/packages/IMAS -name "*.jl" 2>/dev/null | xargs grep -l "Pfusion" 2>/dev/null | head -5
