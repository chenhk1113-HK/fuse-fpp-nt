using Pkg
# Just a one-shot test: FUSE.case_parameters, init, then dump the profile arrays
# (no actor — that takes 67s; we just want to verify the access path)

println("Loading FUSE...")
using FUSE

# Use a shorter init path — just load defaults
ini, act = FUSE.case_parameters(:FPP)
println("init (no actor)...")
dd = FUSE.init(ini, act)
println("init done. Dumping profile structure:")
cp1d = dd.core_profiles.profiles_1d[]
println("  rho: ", length(cp1d.grid.rho_tor_norm), " points, first=", cp1d.grid.rho_tor_norm[1], " last=", cp1d.grid.rho_tor_norm[end])
# electrons is a single-fluid field
println("  Te: ", length(cp1d.electrons.temperature), " points, first=", cp1d.electrons.temperature[1])
# ion is an IDSvector of ion species — use t_i_average (computed by FUSE) or ion[1]
if length(cp1d.ion) > 0
    println("  ion species: ", length(cp1d.ion), " (", [cp1d.ion[k].label for k in 1:length(cp1d.ion)], ")")
    println("  Ti (ion[1]): ", length(cp1d.ion[1].temperature), " points, first=", cp1d.ion[1].temperature[1])
end
println("  t_i_average: ", length(cp1d.t_i_average), " points, first=", cp1d.t_i_average[1])
println("  ne: ", length(cp1d.electrons.density), " points, first=", cp1d.electrons.density[1])
println("  has grid field: ", hasfield(typeof(cp1d.grid), :rho_tor_norm))

# Try writing
using JSON
# Use t_i_average (FUSE's ion-temperature-average field) for Ti
profile_data = Dict(
    "rho" => collect(cp1d.grid.rho_tor_norm),
    "Te_kev" => collect(cp1d.electrons.temperature) ./ 1e3,
    "Ti_kev" => collect(cp1d.t_i_average) ./ 1e3,
    "ne_1e20" => collect(cp1d.electrons.density) ./ 1e20,
)
write("/tmp/fuse_profiles_debug.json", JSON.json(profile_data))
println("saved /tmp/fuse_profiles_debug.json")
