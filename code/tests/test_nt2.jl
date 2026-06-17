using FUSE

println("→ FUSE loaded; version: ", pkgversion(FUSE))
println()

# Mirror the apply block: FPP, δ=-0.4, κ=1.85, B0=4.7, Paux=90
t0 = time()
ini, act = FUSE.case_parameters(:FPP)
ini.equilibrium.ip = 8.0e6
ini.equilibrium.B0 = 4.7
ini.equilibrium.κ = 1.85
ini.equilibrium.δ = -0.4
delta = -0.4
println("→ Apply block: set flux-matcher H98=1.25 for NT")
try
    act.ActorFluxMatcher.scale_turbulence_law = :h98
    act.ActorFluxMatcher.scale_turbulence_value = 1.25
    println("  [NT] OK")
catch e
    println("  [NT] WARN: ", e)
end
println("  case_parameters: ", round(time()-t0, digits=2), "s")

t1 = time()
dd = FUSE.init(ini, act)
println("  init: ", round(time()-t1, digits=2), "s")

try
    n = length(act.ActorSimpleEC.actuator)
    for k in 1:n
        act.ActorSimpleEC.actuator[k].power_launched = 90e6 / n
    end
catch
end

t2 = time()
try
    FUSE.ActorStationaryPlasma(dd, act)
    println("  actor: ", round(time()-t2, digits=2), "s")
catch actor_err
    println("  actor FAILED (partial state preserved): ", typeof(actor_err))
    if delta < 0
        println("  [NT] Inverted-D MHD hit. The equilibrium should still be populated.")
    end
end
println("→ Total: ", round(time()-t0, digits=2), "s")
println()

# === Mirror the caption block's reads ===
local Pfus = NaN
local Paux = NaN
try
    Pfus = dd.thermal_power.pfusion
catch
end
if isnan(Pfus) || Pfus == 0
    try
        Pfus = dd.bop.pfusion
    catch
    end
end
try
    Paux = get(dd.core_sources, :electrons, :power_thermal, :total, 0.0) +
           get(dd.core_sources, :ion, :power_thermal, :total, 0.0)
catch
end
if isnan(Paux) || Paux == 0
    try
        Paux = sum([a.power_launched for a in act.ActorSimpleEC.actuator])
    catch
    end
end

local delta_resolved = NaN
try
    delta_resolved = dd.equilibrium.time_slice[1].boundary.triangularity
catch
end
if isnan(delta_resolved)
    try
        delta_resolved = ini.equilibrium.δ
    catch
    end
end

println("=" ^ 60)
println("RESULTS (with resilience patches applied)")
println("=" ^ 60)
println("Pfus: ", isnan(Pfus) ? "NaN" : string(round(Pfus/1e6, digits=2), " MW"))
println("Paux: ", isnan(Paux) ? "NaN" : string(round(Paux/1e6, digits=2), " MW"))
if !isnan(Pfus) && !isnan(Paux) && Paux > 0
    println("Q = ", round(Pfus/Paux, digits=3))
end
println("Resolved δ: ", round(delta_resolved, digits=4))
println("δ < 0 ? ", delta_resolved < 0 ? "YES — INVERTED-D badge will show" : "no")

# Save profiles if available
try
    using JSON
    profiles = Dict(
        "delta_resolved" => delta_resolved,
        "Pfus_W" => Pfus,
        "Paux_W" => Paux,
        "Q" => isnan(Pfus) || isnan(Paux) || Paux == 0 ? NaN : Pfus/Paux,
        "is_negative_triangularity" => delta_resolved < 0,
        "machine" => "FPP",
        "ini_delta" => -0.4,
        "H98_target" => 1.25,
    )
    # Try to get profiles if available
    try
        profiles["rho"] = collect(dd.core_profiles.profiles_1d.rho_tor_norm)
        profiles["Te_eV"] = collect(dd.core_profiles.profiles_1d.electrons.temperature)
        profiles["ne_m3"] = collect(dd.core_profiles.profiles_1d.electrons.density)
        println("Profile arrays saved: ", length(profiles["rho"]), " points")
    catch e
        println("Profiles not available (likely partial state): ", e)
    end
    open("/home/lamkuenai/fuse_nt_profiles.json", "w") do io
        JSON.print(io, profiles, 2)
    end
    println("✓ Saved /home/lamkuenai/fuse_nt_profiles.json")
catch e
    println("Could not save JSON: ", e)
end

println()
println("→ Full key-numbers digest:")
FUSE.digest(dd)

# Also save the cross-section plot
println()
println("→ Saving cross-section plot...")
try
    using Plots
    plt = FUSE.plot(dd.equilibrium; cx=true, show_x_points=true)
    savefig(plt, "/home/lamkuenai/fuse_nt_crosssection.png")
    println("✓ Saved /home/lamkuenai/fuse_nt_crosssection.png")
catch e
    println("Could not save cross-section: ", e)
end
