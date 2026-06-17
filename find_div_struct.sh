#!/bin/bash
find /home/lamkuenai/.julia/packages/IMAS -name "*.jl" 2>/dev/null | xargs grep -l "divertors.divertor\[" 2>/dev/null | head -5
echo ""
find /home/lamkuenai/.julia/packages/IMAS -name "*.h5" 2>/dev/null | head -3
echo ""
# Look at the IMAS dict structure for divertors
find /home/lamkuenai/.julia/packages/IMAS -name "divertor*" 2>/dev/null | head -5
