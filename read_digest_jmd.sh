#!/bin/bash
echo "=== digest.jmd size ==="
wc -l /home/lamkuenai/.julia/packages/FUSE/lR86C/ext/digest.jmd
echo ""
echo "=== Pfusion / power_fusion / alpha in digest.jmd ==="
grep -n -E "Pfusion|power_fusion|alpha|Qfusion|power_thermal|Qfusion" /home/lamkuenai/.julia/packages/FUSE/lR86C/ext/digest.jmd | head -30
