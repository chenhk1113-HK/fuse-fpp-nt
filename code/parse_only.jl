try
    Meta.parse(read("/home/lamkuenai/fuse_engine.jl", String))
    println("PARSE_OK")
catch e
    println("PARSE_FAIL: ", e)
end
