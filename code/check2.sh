export PATH=/home/lamkuenai/.julia/juliaup/julia-1.12.6+0.x64.linux.gnu/bin:$PATH
julia -e 'try; Meta.parse(read("/home/lamkuenai/fuse_engine.jl", String)); println("PARSE_OK"); catch e; println("PARSE_FAIL: ", e); end' 2>&1
