try
    src = read("/home/lamkuenai/fuse_engine.jl", String)
    exprs = Meta.parseall(src; filename="/home/lamkuenai/fuse_engine.jl")
    println("PARSE_OK (", length(exprs), " expressions)")
catch e
    println("PARSE_FAIL: ", e)
    if isdefined(e, :detail) && !isnothing(e.detail)
        println("  detail: ", e.detail)
    end
end
