using FUSE

println("→ FUSE loaded; version: ", pkgversion(FUSE))
println()

println("→ Loading FPP case...")
t0 = time()
ini, act = FUSE.case_parameters(:FPP)
println("  case_parameters: ", round(time()-t0, digits=2), "s")

# Match the slider defaults (FPP baseline + our test delta=-0.4)
ini.equilibrium.ip = 8.0e6
ini.equilibrium.B0 = 4.7
ini.equilibrium.κ = 1.85
ini.equilibrium.δ = -0.4   # NEGATIVE TRIANGULARITY (Inverted-D)

println("→ Test the NT path: set flux-matcher H98 target...")
try
    act.ActorFluxMatcher.scale_turbulence_law = :h98
    act.ActorFluxMatcher.scale_turbulence_value = 1.25
    println("  [NT] OK: H98 target = 1.25 set on ActorFluxMatcher")
    println("    scale_turbulence_law = ", act.ActorFluxMatcher.scale_turbulence_law)
    println("    scale_turbulence_value = ", act.ActorFluxMatcher.scale_turbulence_value)
catch e
    println("  [NT] FAIL: ", e)
    rethrow(e)
end

println()
println("→ Initializing...")
t1 = time()
dd = FUSE.init(ini, act)
println("  init: ", round(time()-t1, digits=2), "s")

println("→ Setting Paux = 90 MW across ", length(act.ActorSimpleEC.actuator), " EC actuators")
try
    n = length(act.ActorSimpleEC.actuator)
    for k in 1:n
        act.ActorSimpleEC.actuator[k].power_launched = 90e6 / n
    end
catch e
    println("  WARN: ", e)
end

println()
println("→ Running ActorStationaryPlasma with NT...")
t2 = time()
try
    FUSE.ActorStationaryPlasma(dd, act)
    println("  actor: ", round(time()-t2, digits=2), "s")
catch e
    println("  actor FAILED: ", e)
    println("  (continuing to print whatever partial state we have)")
end

println()
println("=" ^ 60)
println("RESULTS")
println("=" ^ 60)
println()

# Read resolved δ from equilibrium
delta_resolved = NaN
try
    delta_resolved = dd.equilibrium.time_slice[1].boundary.triangularity
    println("Resolved triangularity δ: ", round(delta_resolved, digits=4))
catch e
    println("Could not read resolved δ: ", e)
end

# Read Pfus, Paux
Pfus = NaN
Paux = NaN
try
    Pfus = dd.thermal_power.pfusion
catch e
end
try
    Paux = get(dd.core_sources, :electrons, :power_thermal, :total, 0.0) +
           get(dd.core_sources, :ion, :power_thermal, :total, 0.0)
catch e
end

println("Pfus: ", Pfus, " W = ", round(Pfus/1e6, digits=2), " MW")
println("Paux: ", Paux, " W = ", round(Paux/1e6, digits=2), " MW")
if !isnan(Pfus) && !isnan(Paux) && Paux > 0
    println("Q = Pfus/Paux = ", round(Pfus/Paux, digits=3))
end
println()

# Profile peak temperatures
try
    Te = dd.core_profiles.profiles_1d.electrons.temperature
    Ti = dd.core_profiles.profiles_1d.t_i_average
    rho = dd.core_profiles.profiles_1d.rho_tor_norm
    println("Te(0): ", round(Te[1]/1e3, digits=2), " keV")
    println("Ti(0): ", round(Ti[1]/1e3, digits=2), " keV")
    println("Te(ρ=0.95): ", round(Te[argmin(abs.(rho .- 0.95))]/1e3, digits=2), " keV  (pedestal check)")
    println("Ti(ρ=0.95): ", round(Ti[argmin(abs.(rho .- 0.95))]/1e3, digits=2), " keV")
    # If Te doesn't drop > 5x from peak to near-edge, it's a smooth L-mode profile
    if Te[1] / Te[end] < 5
        println("→ Te profile is SMOOTH (ratio core/edge < 5): consistent with L-mode edge, no H-mode pedestal")
    else
        println("→ Te profile has a STEEP gradient: pedestal present")
    end
catch e
    println("Could not read profiles: ", e)
end

println()
println("→ Full key-numbers digest:")
println("-" ^ 60)
FUSE.digest(dd)
println("-" ^ 60)

# Save the key artifacts for cross-section image later
using JSON
profiles = Dict(
    "rho" => collect(dd.core_profiles.profiles_1d.rho_tor_norm),
    "Te_eV" => collect(dd.core_profiles.profiles_1d.electrons.temperature),
    "Ti_eV" => collect(dd.core_profiles.profiles_1d.t_i_average),
    "ne_m3" => collect(dd.core_profiles.profiles_1d.electrons.density),
    "Pfus_W" => Pfus,
    "Paux_W" => Paux,
    "Q" => isnan(Pfus) || isnan(Paux) || Paux == 0 ? NaN : Pfus/Paux,
    "delta_resolved" => delta_resolved,
    "machine" => "FPP",
    "ini_delta" => -0.4,
    "H98_target" => 1.25,
    "is_negative_triangularity" => delta_resolved < 0,
)
open("/tmp/fuse_nt_profiles.json", "w") do io
    JSON.print(io, profiles, 2)
end
println()
println("✓ Saved /tmp/fuse_nt_profiles.json")
