#!/bin/bash
echo "=== ENGINE FILE ==="
ls -la /home/lamkuenai/fuse_engine.jl
wc -l /home/lamkuenai/fuse_engine.jl
md5sum /home/lamkuenai/fuse_engine.jl

echo ""
echo "=== PATCHED BoundaryPlasmaModels ==="
ls -la /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/LengyelHeatFluxModel.jl*
md5sum /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/LengyelHeatFluxModel.jl
md5sum /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/Lengyel_from_dd.jl
md5sum /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/StangebyModel/Stangeby_from_dd.jl

echo ""
echo "=== DIFF: LENGYEL HEAT FLUX MODEL (IMASutils patch) ==="
diff -u /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/LengyelHeatFluxModel.jl.bak_20260615 /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/LengyelHeatFluxModel.jl

echo ""
echo "=== LENGYEL setup_model signature (strike_index kwarg) ==="
sed -n '/^function setup_model/,/^end/p' /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/LengyelModel/Lengyel_from_dd.jl | head -35

echo ""
echo "=== STANGEBY setup_model signature (strike_index kwarg) ==="
sed -n '/^function setup_model/,/^end/p' /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/StangebyModel/Stangeby_from_dd.jl | head -35

echo ""
echo "=== PACKAGE VERSIONS ==="
/home/lamkuenai/.juliaup/bin/julia --startup-file=no -e 'using Pkg; Pkg.status(["FUSE","IMAS","BoundaryPlasmaModels","ADAS","SimulationParameters"])' 2>&1 | head -30

echo ""
echo "=== JULIA VERSION ==="
/home/lamkuenai/.juliaup/bin/julia --version

echo ""
echo "=== BOUNDARY PLASMA MODELS PACKAGE HASH ==="
ls -la /home/lamkuenai/.julia/packages/BoundaryPlasmaModels/ 2>&1
