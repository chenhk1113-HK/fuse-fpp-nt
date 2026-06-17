src = read("/home/lamkuenai/fuse_engine.jl", String)
lines = split(src, '\n')
# Wrap in a function so partial parses surface
buf = IOBuffer()
for (i, ln) in enumerate(lines)
    print(buf, ln, '\n')
    seek(buf, 0)
    s = read(buf, String)
    try
        Meta.parse(s)
        seekstart(buf)
        truncate(buf, 0)
    catch e
        # tolerate partial/incomplete
        seekstart(buf)
    end
end
# Final check
seek(buf, 0)
s = read(buf, String)
try
    Meta.parse(s)
    println("PARSE_OK")
catch e
    println("PARSE_FAIL: ", e)
    if isdefined(e, :line)
        println("  at line ", e.line)
    end
end
