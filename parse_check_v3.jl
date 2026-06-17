src = read("/home/lamkuenai/fuse_engine.jl", String)
try
    ex = Meta.parseall(src)
    println("PARSE OK (", length(src), " bytes)")
catch e
    println("PARSE FAIL: ", e)
    exit(1)
end
