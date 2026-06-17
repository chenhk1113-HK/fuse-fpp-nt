#!/bin/bash
JULIA=/home/lamkuenai/.juliaup/bin/julia
ENGINE=/home/lamkuenai/fuse_engine.jl
TMP=/tmp/parse_check.jl

cat > "$TMP" << 'EOF'
src = read("/home/lamkuenai/fuse_engine.jl", String)
try
    ex = Meta.parseall(src)
    println("PARSE OK (", length(src), " bytes parsed)")
catch e
    println("PARSE FAIL: ", e)
    exit(1)
end
EOF

"$JULIA" "$TMP"
RC=$?
rm -f "$TMP"
exit $RC
