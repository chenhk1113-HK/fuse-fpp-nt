#!/bin/bash
export PATH="$HOME/.juliaup/bin:$PATH"
export JULIA_NUM_THREADS=24
cd ~
exec julia --color=no --startup-file=no /home/lamkuenai/test_nt.jl
