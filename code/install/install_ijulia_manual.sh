#!/bin/bash
set -e
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS=24
export OPENBLAS_NUM_THREADS=24

# Activate the Jupyter venv so IJulia picks up our jupyter
source $HOME/.venv-fuse/bin/activate
echo "Python: $(which python)  ($(python --version))"
echo "Jupyter: $(which jupyter)"
echo "JULIA_NUM_THREADS=$JULIA_NUM_THREADS"
echo

echo "=== Adding IJulia to the Julia depot ==="
julia -e 'using Pkg; Pkg.add("IJulia")'

echo
echo "=== Building IJulia against the venv's Python ==="
julia -e 'using Pkg; Pkg.build("IJulia")'

echo
echo "=== Installing single-thread kernel: \"Julia 1.12 (FUSE)\" ==="
julia -e 'using IJulia; IJulia.installkernel("Julia 1.12 (FUSE)"; env=Dict("JULIA_NUM_THREADS"=>"1"))'

echo
echo "=== Installing multi-thread kernel: \"Julia 1.12 (FUSE, 24 threads)\" ==="
julia -e 'using IJulia; IJulia.installkernel("Julia 1.12 (FUSE, 24 threads)"; env=Dict("JULIA_NUM_THREADS"=>"24"))'

echo
echo "=== Kernels installed ==="
jupyter kernelspec list

echo
echo "=== IJULIA INSTALL DONE ==="
