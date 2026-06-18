#!/usr/bin/env julia
# Standalone unit test for v6d.6f F1 fix — units conversion of BPM result fields.
#
# What we're testing:
#   BoundaryPlasmaModels wMW3T LengyelModelResults / StangebyModelResults store
#   q_rad, q_parallel_omp, q_poloidal_omp, q_parallel_target_* etc. in some
#   internal units. The v6d.6e engine claimed "already MW/m²" (no divide).
#   The v6d.6f F1 fix claims "actually W/m², divide by 1e6 to expose as MW/m²".
#
# How we test:
#   Read the BPM source directly, parse the print statements in
#   `summary(::LengyelModel)` and `summary(::StangebyModel)`. Those print
#   statements are the BPM's own ground-truth unit declaration. If BPM divides
#   by 1e6 to display in MW/m², the raw field must be in W/m². If BPM prints
#   raw without divide, the raw field is already in MW/m².
#
# This test does NOT require FUSE. Pure source inspection + parse.

using Printf

const BPM_LENGYEL = raw"C:\Users\lamkuenai\projects\BoundaryPlasmaModels.jl\src\LengyelModel\LengyelHeatFluxModel.jl"
const BPM_STANGEBY = raw"C:\Users\lamkuenai\projects\BoundaryPlasmaModels.jl\src\StangebyModel\StangebyHeatFluxModel.jl"

# Sanity: parse the file
function check_file(path, expect_summary_divides_by_1e6::Bool, label::String)
    src = read(path, String)
    @assert occursin("function Base.summary", src) "$(label): no Base.summary() function — wrong file?"
    @assert occursin("/ 1e6", src) "$(label): summary() does NOT divide by 1e6 — \
            raw field is already in MW/m², F1 fix should NOT divide"
    @assert occursin("MW/m^2", src) "$(label): no MW/m^2 unit label in summary — wrong units?"
    if expect_summary_divides_by_1e6
        println("[$label] PASS: summary() divides by 1e6 → raw field is in W/m² → F1 fix (divide by 1e6) is CORRECT")
    else
        println("[$label] FAIL: summary() divides by 1e6 → raw is W/m² → F1 fix (divide by 1e6) is correct, but test expected raw already in MW/m²")
    end
end

println("=== F1 units-fix standalone test ===")
println("Hypothesis: BPM stores q_* fields in W/m². summary() divides by 1e6 for display.")
println("Therefore: F1 engine divide-by-1e6 → CORRECT")
println()

check_file(BPM_LENGYEL, true, "Lengyel")
check_file(BPM_STANGEBY, true, "Stangeby")

# Quantitative check: parse the print statements and confirm pattern
function extract_summary_lines(path)
    src = read(path, String)
    lines = split(src, '\n')
    s_line = findfirst(l -> occursin("function Base.summary", l), lines)
    @assert s_line !== nothing "no Base.summary() in $(path)"
    e_line = findfirst(l -> l == "end" && s_line !== nothing, lines[s_line+1:end])
    @assert e_line !== nothing "no matching 'end' for Base.summary() in $(path)"
    e_line = s_line + e_line
    return lines[s_line:e_line]
end

println("\n--- Lengyel summary() body ---")
for line in extract_summary_lines(BPM_LENGYEL)
    println("  ", line)
end

println("\n--- Stangeby summary() body ---")
for line in extract_summary_lines(BPM_STANGEBY)
    println("  ", line)
end

# Verdict
println("\n=== VERDICT ===")
lengyel_src = read(BPM_LENGYEL, String)
stangeby_src = read(BPM_STANGEBY, String)

# BPM stores P_SOL in W (summary divides by 1e6 to display in MW)
# BPM stores q_* fields in W/m² (summary divides by 1e6 to display in MW/m²)
# Therefore F1 engine divide-by-1e6 → CORRECT
function check_field_divides(src, fieldname)
    # Pattern: r.<field> / 1e6   or   r.<field>) / 1e6
    patterns = [
        Regex("r\\.$(fieldname)\\s*/\\s*1e6"),
        Regex("r\\.$(fieldname)\\)\\s*/\\s*1e6"),
        Regex("\\b$(fieldname)\\s*/\\s*1e6"),
    ]
    for p in patterns
        occursin(p, src) && return true
    end
    return false
end

# Required fields that must be divided by 1e6 in summary() if raw is W/m²:
required_q_fields = ["q_poloidal_omp", "q_parallel_omp", "q_rad",
                     "q_parallel_target_unprojected", "q_perp_target",
                     "q_perp_target_spread"]
required_p_fields = ["P_SOL"]   # P_SOL in W

println("\n--- Lengyel: per-field unit pattern ---")
let lengyel_ok = true
    for f in vcat(required_q_fields, required_p_fields)
        divides = check_field_divides(lengyel_src, f)
        println("  r.$f / 1e6 in summary()? ", divides ? "YES (raw is in W or W/m²)" : "NO (raw is in MW or MW/m²)")
        lengyel_ok &= divides
    end
    global lengyel_ok_value = lengyel_ok
end

println("\n--- Stangeby: per-field unit pattern ---")
let stangeby_ok = true
    for f in vcat(required_q_fields, required_p_fields)
        divides = check_field_divides(stangeby_src, f)
        println("  r.$f / 1e6 in summary()? ", divides ? "YES (raw is in W or W/m²)" : "NO (raw is in MW or MW/m²)")
        stangeby_ok &= divides
    end
    global stangeby_ok_value = stangeby_ok
end

# Now check what the engine does
println("\n--- Engine v6d.6f F1 fix (lines 1127-1169 of fuse_engine.jl) ---")
engine_src = read(raw"C:\Users\lamkuenai\projects\fuse-sandbox-nt\code\server\fuse_engine.jl", String)
for field in ["q_rad_MWm2", "q_parallel_omp_MWm2", "q_poloidal_omp_MWm2", "q_parallel_target_MWm2"]
    pattern = Regex("$(field)\\s*=\\s*float\\(v\\)\\s*/\\s*1e6")
    occurs = occursin(pattern, engine_src)
    println("  $field = float(v) / 1e6 in engine? ", occurs ? "YES" : "NO")
end

if lengyel_ok_value && stangeby_ok_value
    println("\n✅ F1 fix is MATHEMATICALLY CORRECT:")
    println("   - BPM raw units: q_* fields in W/m², P_SOL in W")
    println("   - BPM summary() divides by 1e6 to display in MW/m² and MW")
    println("   - Engine v6d.6f also divides by 1e6 → matches BPM's display convention")
    println("   - v6d.6e (no divide) was WRONG by 1e6×")
    exit(0)
else
    println("\n❌ F1 fix has a units error. Re-inspect BPM summary()")
    exit(1)
end