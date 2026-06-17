#!/bin/bash
# Probe what's actually in dd.divertors after ActorDivertors ran
JULIA=/home/lamkuenai/.juliaup/bin/julia
cat > /tmp/probe_div.jl << 'EOF'
using FUSE, IMAS, JSON
dd = IMAS.dd()
ini, act = FUSE.case_parameters(:FPP)
ini.equilibrium.ip = 8e6
ini.equilibrium.B0 = 4.7
ini.equilibrium.κ = 1.85
ini.equilibrium.δ = -0.1
act.ActorStationaryPlasma.model = :NoOperation  # already default
# Just check the divertor data structure (without actually running FUSE)
println("=== FPP ini has divertor? ===")
println("ini has divertor field: ", hasproperty(ini, :divertor))
println("act has ActorDivertors: ", hasproperty(act, :ActorDivertors))
if hasproperty(act, :ActorDivertors)
    ad = act.ActorDivertors
    println("ActorDivertors fields: ", fieldnames(typeof(ad)))
    for fn in fieldnames(typeof(ad))
        v = getfield(ad, fn)
        println("  $fn = $v")
    end
end
EOF
"$JULIA" /tmp/probe_div.jl
