#!/bin/bash
# Check the divertor.jl in FUSE that documents the data structure
echo "=== divertor totals function ==="
grep -n -A20 "function divertor_totals_from_targets" /home/lamkuenai/.julia/packages/FUSE/lR86C/src/actors/divertors/divertors_actor.jl 2>&1
echo ""
echo "=== look for the IMAS populate_divertor_targets function ==="
grep -rn "populate_divertor_targets_from_sol\|power_flux_peak\|wetted_area" /home/lamkuenai/.julia/packages/IMAS/ 2>&1 | head -20
