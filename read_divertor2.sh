#!/bin/bash
echo "=== What fields does ActorDivertors populate? ==="
grep -n -E "dd\.divertors|heat_load|q_par|target|private|impurity" /home/lamkuenai/.julia/packages/FUSE/lR86C/src/actors/divertors/divertors_actor.jl | head -40
echo ""
echo "=== Length of actor ==="
wc -l /home/lamkuenai/.julia/packages/FUSE/lR86C/src/actors/divertors/divertors_actor.jl
