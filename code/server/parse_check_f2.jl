# Parse-check the F2-patched BPM source files (Lengyel_from_dd, Stangeby_from_dd).
# Run: julia --startup-file=no code/server/parse_check_f2.jl

using Base.Meta

bpm_dir = joinpath(homedir(), "projects", "BoundaryPlasmaModels.jl", "src")
files = [
    joinpath(bpm_dir, "LengyelModel", "Lengyel_from_dd.jl"),
    joinpath(bpm_dir, "StangebyModel", "Stangeby_from_dd.jl"),
]

n_errs = 0
for f in files
    println("--- ", f, " ---")
    src = read(f, String)
    try
        n_stmts = length(Meta.parseall(src))
        println("  OK: $(n_stmts) top-level stmts")
    catch e
        println("  PARSE ERROR: ", e)
        global n_errs += 1
    end
end

# Verify the F2 marker is present
for f in files
    src = read(f, String)
    if occursin("p_sol_efl = IMAS.power_sol", src)
        println("  F2 MARKER PRESENT: ", f)
    else
        println("  F2 MARKER MISSING: ", f)
        global n_errs += 1
    end
end

if n_errs > 0
    println("FAILED: $(n_errs) errors")
    exit(1)
else
    println("PASSED")
end
