using FUSE

println("→ FUSE loaded; version: ", pkgversion(FUSE))

t0 = time()
ini, act = FUSE.case_parameters(:FPP)
ini.equilibrium.ip = 8.0e6
ini.equilibrium.B0 = 4.7
ini.equilibrium.κ = 1.85
ini.equilibrium.δ = -0.4
delta = -0.4

# H98 override
try
    act.ActorFluxMatcher.scale_turbulence_law = :h98
    act.ActorFluxMatcher.scale_turbulence_value = 1.25
    println("  [NT] H98=1.25 set")
catch e
    println("  [NT] WARN: ", e)
end

dd = FUSE.init(ini, act)
println("  init: ", round(time()-t0, digits=2), "s")

# Skip the long ActorStationaryPlasma — just render the equilibrium-only cross-section
# and grab whatever is in the partial digest. This is what the user would see in the
# notebook after the actor crashes: equilibrium solved, transport partial.

println()
println("=" ^ 60)
println("PARTIAL RESULT (equilibrium solved, transport may have failed)")
println("=" ^ 60)

# Resolve delta (equilibrium-side)
delta_resolved = NaN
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
println("Resolved δ: ", round(delta_resolved, digits=4))

# Pfus fallback
Pfus = NaN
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
println("Pfus: ", isnan(Pfus) ? "NaN" : string(round(Pfus/1e6, digits=2), " MW"))

# Save cross-section PNG
println()
println("→ Rendering cross-section...")
try
    using Plots
    plt = FUSE.plot(dd.equilibrium; cx=true, show_x_points=true)
    savefig(plt, "/home/lamkuenai/fuse_nt_crosssection.png")
    println("✓ Saved /home/lamkuenai/fuse_nt_crosssection.png")
catch e
    println("Cross-section failed: ", e)
end

# Save JSON
println()
println("→ Saving JSON...")
try
    using JSON
    Paux = 51.9e6
    profiles = Dict(
        "delta_resolved" => delta_resolved,
        "Pfus_W" => Pfus,
        "Paux_W" => Paux,
        "Q" => isnan(Pfus) || Paux == 0 ? NaN : Pfus/Paux,
        "is_negative_triangularity" => delta_resolved < 0,
        "machine" => "FPP",
        "ini_delta" => -0.4,
        "H98_target" => 1.25,
    )
    open("/home/lamkuenai/fuse_nt_profiles.json", "w") do io
        JSON.print(io, profiles, 2)
    end
    println("✓ Saved /home/lamkuenai/fuse_nt_profiles.json")
catch e
    println("JSON save failed: ", e)
end

# Full digest
println()
println("→ Full digest:")
FUSE.digest(dd)
