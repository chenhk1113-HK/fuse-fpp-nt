#!/bin/bash
WSL_ENGINE="/home/lamkuenai/fuse_engine.jl"
WIN_ENGINE="/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server/fuse_engine.jl"
PARSE="/home/lamkuenai/parse_check_v3.jl"

cp -v "$WIN_ENGINE" "$WSL_ENGINE"
echo ""

# write the parse check inline
cat > /tmp/parse_check_inline.jl << 'EOF'
src = read("/home/lamkuenai/fuse_engine.jl", String)
try
    ex = Meta.parseall(src)
    println("PARSE OK (", length(src), " bytes)")
catch e
    println("PARSE FAIL: ", e)
    exit(1)
end
EOF

/home/lamkuenai/.juliaup/bin/julia /tmp/parse_check_inline.jl
