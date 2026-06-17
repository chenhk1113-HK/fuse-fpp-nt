#!/bin/bash
echo "=== extract.jl: what functions are defined ==="
grep -n -E "Pfusion|power_fusion|Qfusion|alpha|power_thermal|power_launched" /home/lamkuenai/.julia/packages/IMAS/GNA9N/src/extract/extract.jl | head -40
