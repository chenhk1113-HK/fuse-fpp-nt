#!/bin/bash
echo "=== divertors_actor.jl (first 100 lines) ==="
head -100 /home/lamkuenai/.julia/packages/FUSE/lR86C/src/actors/divertors/divertors_actor.jl
echo ""
echo "=== sol/ subdir ==="
ls /home/lamkuenai/.julia/packages/FUSE/lR86C/src/actors/sol/ 2>/dev/null
echo ""
echo "=== BCsBoundaryPlasmaModels? ==="
ls /home/lamkuenai/.julia/packages/ | grep -i "boundary" 2>/dev/null
