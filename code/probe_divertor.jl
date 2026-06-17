using FUSE
using IMAS
using JSON3

# Load the most recent divertor run from result.json
const OUT = "/mnt/c/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/20260615_105755_FPP_b4.7_i8.0_dn0p10_DIV"
dd = IMAS.json2imas(joinpath(OUT, "result.json"))

println("=" ^ 70)
println("DIVERTOR STRUCTURE PROBE")
println("=" ^ 70)

try
    println("\n[1] dd.divertors has fields:")
    for fn in fieldnames(typeof(dd.divertors))
        println("  - ", fn)
    end
catch e
    println("ERROR dumping dd.divertors: ", e)
end

try
    println("\n[2] dd.divertors.divertor size: ", length(dd.divertors.divertor))
    for (i, div) in enumerate(dd.divertors.divertor)
        println("  divertor[", i, "]:")
        for fn in fieldnames(typeof(div))
            val = getfield(div, fn)
            sz = try length(val) catch _ 0 end
            println("    - ", fn, "  (size=", sz, ")")
        end
        if !isempty(div.target)
            println("    target[1] fields:")
            for fn in fieldnames(typeof(div.target[1]))
                val = getfield(div.target[1], fn)
                tname = string(typeof(val))
                println("      - ", fn, " :: ", tname)
            end
            println("    target[1] two_point_model fields:")
            try
                for fn in fieldnames(typeof(div.target[1].two_point_model))
                    println("        .", fn)
                end
            catch e
                println("        ERROR: ", e)
            end
        end
    end
catch e
    println("ERROR: ", e)
end

# Try every likely field name
println("\n[3] Trying common IMAS field names on target[1]:")
tgt = nothing
try
    for div in dd.divertors.divertor
        if !isempty(div.target)
            tgt = div.target[1]
            break
        end
    end
catch
end

if tgt !== nothing
    for path in [
        (:power_flux_peak,),
        (:power_conducted,),
        (:wetted_area,),
        (:power_incident,),
        (:peak_heat_flux,),
        (:heat_flux_peak,),
        (:q_par,),
        (:q_perp,),
        (:heat_load,),
        (:power_load,),
    ]
        try
            v = getproperty(tgt, path[1])
            if v isa AbstractArray
                if !isempty(v)
                    println("  tgt.", path[1], "[] = ", v[])
                end
            else
                println("  tgt.", path[1], " = ", v)
            end
        catch e
            println("  tgt.", path[1], " -- missing: ", typeof(e).name.name)
        end
    end

    # Recursive dump of two_point_model
    println("\n[4] target[1].two_point_model struct fields and values:")
    try
        tpm = tgt.two_point_model
        for fn in fieldnames(typeof(tpm))
            v = getfield(tpm, fn)
            tname = string(typeof(v))
            if v isa AbstractArray
                if !isempty(v)
                    println("  .", fn, "[1] = ", v[], " :: ", tname)
                else
                    println("  .", fn, " = <empty> :: ", tname)
                end
            else
                println("  .", fn, " = ", v, " :: ", tname)
            end
        end
    catch e
        println("  ERROR: ", e)
    end
end

println("\nDONE")
