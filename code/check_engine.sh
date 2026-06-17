cd /home/lamkuenai
export PATH=/home/lamkuenai/.julia/juliaup/julia-1.12.6+0.x64.linux.gnu/bin:$PATH
julia -e 'Meta.parse(read("/home/lamkuenai/fuse_engine.jl", String)); println("PARSE OK")' 2>&1 | tail -5
