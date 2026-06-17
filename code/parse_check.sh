#!/bin/bash
PATH_BIN=/home/lamkuenai/.julia/juliaup/julia-1.12.6+0.x64.linux.gnu/bin
export PATH="$PATH_BIN:$PATH"
cp /mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/parse_only.jl /tmp/parse_only.jl
julia /tmp/parse_only.jl 2>&1 | tail -5
