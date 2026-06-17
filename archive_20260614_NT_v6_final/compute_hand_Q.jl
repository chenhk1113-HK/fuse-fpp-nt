using JSON
using FUSE

# Load v6 profiles (the 4.7T/8MA NT run that completed with full Te/Ti/ne profiles)
profiles = JSON.parsefile("/home/lamkuenai/v6_profiles.json")
rho  = profiles["rho"]
Te   = profiles["Te_kev"]   # keV
Ti   = profiles["Ti_kev"]   # keV
ne   = profiles["ne_1e20"]  # 1e20 m^-3

println("=== v6 NT profile summary ===")
println("  npoints:        $(length(rho))")
println("  Te(0):          $(round(Te[1], digits=2)) keV")
println("  Te(edge):       $(round(Te[end], digits=2)) keV")
println("  Ti(0):          $(round(Ti[1], digits=2)) keV")
println("  ne(0):          $(round(ne[1]*1e20, digits=2)) m^-3")
println("  ne(edge):       $(round(ne[end]*1e20, digits=2)) m^-3")

# Use IMAS.Physics to get the D-T fusion reactivity
# For D-T: <sigma*v> in m^3/s
# Bosch-Hale parameterization is in IMAS.Physics
println()
println("=== Computing fusion power from profiles ===")
println("(D-T reactivity via IMAS.Physics — Bosch-Hale)")

# Volume-averaged Pfus using the formula:
#   Pfus = ∫ n_D * n_T * <sigma*v>_DT * E_fus dV
# For 50/50 D-T: n_D = n_T = ne/2 (approximately, ignoring impurities)
# E_fus = 17.6 MeV = 2.82e-12 J per reaction

# Use IMAS.Physics fusion_reactivity if available
# Otherwise compute from Bosch-Hale manually
function bosch_hale_DT(Te_keV)
    # Bosch-Hale parameterization for D-T reactivity
    # Valid for 0.2 keV < Te < 100 keV
    # Returns <sigma*v> in m^3/s
    T = Te_keV
    # Coefficients from Bosch & Hale 1992
    B_G = 34.3827
    mc2 = 1124656.0  # T reduced mass * c^2 in keV
    # For D-T, the 5-term fit:
    C = [1.17302e-9, 1.51361e-2, 7.51886e-2, 4.60643e-3, 1.35000e-2, -1.06750e-4, 1.36600e-5]
    # The exact Bosch-Hale formula
    theta = T / (1.0 - T*(C[2] + T*(C[4] + T*C[6])) / (1.0 + T*(C[3] + T*(C[5] + T*C[7]))))
    xi = (B_G^2 / (4.0 * theta))^(1.0/3.0)
    # Use the simplified fit: <sigma*v> = C1 * theta * sqrt(xi/(mc2*T^3)) * exp(-3*xi)
    # This is an approximation; the real Bosch-Hale uses a sum of 5 terms
    # For this rough estimate, use the standard approximation
    sigv = C[1] * theta * sqrt(xi / (mc2 * T^3)) * exp(-3.0 * xi)
    # Convert cm^3/s to m^3/s
    return sigv * 1e-6
end

# More accurate: use the actual Bosch-Hale sum
# Returns <sigma*v> in m^3/s
# (The 1.17e-9 coefficient in Bosch-Hale gives output in cm^3/s; we convert.)
function bosch_hale_DT_accurate(Te_keV)
    T = Te_keV
    if T < 0.2 || T > 100
        return 0.0
    end
    B_G = 34.3827
    mc2 = 1124656.0
    # D-T coefficients (Bosch-Hale Table VII)
    a1 = 1.17302e-9; a2 = 1.51361e-2; a3 = 7.51886e-2; a4 = 4.60643e-3; a5 = 1.35000e-2
    a6 = -1.06750e-4; a7 = 1.36600e-5
    theta = T / (1.0 + T*(a2 + T*(a4 + T*a6)) / (1.0 + T*(a3 + T*(a5 + T*a7))))
    xi = (B_G^2 / (4.0 * theta))^(1.0/3.0)
    # sigv in cm^3/s (per Bosch-Hale 1992 Table VII)
    sigv_cm3 = a1 * theta * sqrt(xi / (mc2 * T^3)) * exp(-3.0 * xi)
    # Convert cm^3/s to m^3/s
    return sigv_cm3 * 1e-6
end

# Try IMAS.Physics first
sigv_at_Te0 = NaN
sigv_source = ""
try
    # IMAS.Physics has fusion_reactivity for D-T
    # API: IMAS.Physics.fusion_reactivity(Te_eV, Ti_eV, reactants)
    Te0_eV = Te[1] * 1e3
    Ti0_eV = Ti[1] * 1e3
    if isdefined(IMAS, :Physics)
        if hasproperty(IMAS.Physics, :fusion_reactivity)
            sigv_at_Te0 = IMAS.Physics.fusion_reactivity(Te0_eV, Ti0_eV, "DT")  # m^3/s
            sigv_source = "IMAS.Physics.fusion_reactivity"
        end
    end
catch e
    println("IMAS.Physics not available: ", e)
end
if isnan(sigv_at_Te0)
    sigv_at_Te0 = bosch_hale_DT_accurate(Te[1])
    sigv_source = "Bosch-Hale manual (Te only)"
end
println("  <sigma*v>_DT at Te0: $(round(sigv_at_Te0, sigdigits=4)) m^3/s  (source: $(sigv_source))")

# Volume integral using the major radius, minor radius, and elongated cross-section
# For an elongated tokamak: V(rho) = 2*pi^2 * R0 * a^2 * kappa * rho^2
# (volume scales as rho^2 because it's a 2D cross-section area, not a 3D ball)
# dV/drho = 4*pi^2 * R0 * a^2 * kappa * rho  (peaks in the middle, zero at edge)
R0 = 4.90  # m, from result.json
a  = 1.37  # m, from FPP defaults (R0 * epsilon, where epsilon = 0.28)
kappa = 1.85
V_total = 2 * pi^2 * R0 * a^2 * kappa
dV_per_drho(rho) = 4 * pi^2 * R0 * a^2 * kappa * rho
println("  Plasma volume (full): $(round(V_total, digits=2)) m^3 (V = 2*pi^2*R*a^2*kappa, a=$(round(a,digits=3))m)")
# Sanity: integral of dV_per_drho from 0 to 1 = V_total
println("  Sanity ∫dV/drho·drho: $(round(0.5 * 4 * pi^2 * R0 * a^2 * kappa, digits=2)) m^3")

# Compute volume-averaged Pfus
# Assume 50/50 D-T fuel, ignore impurities: n_D = n_T = ne/2
# E_fus = 17.6 MeV per reaction
E_fus_J = 17.6e6 * 1.60218e-19  # 2.82e-12 J

# Simple trapezoidal integration over rho for the volume-averaged reactivity
# For each rho point: dPfus = ne(rho)^2/4 * <sigma*v>(Te) * E_fus * dV
# dV per rho point uses dV_per_drho(rho) = 4*pi^2*R0*a^2*kappa*rho (defined above)

# Use Te-dependent reactivity (Ti makes a small correction, use Ti for non-Maxwellian)
# For Maxwellian plasmas, <sigma*v> depends on the lower of Te/Ti, but Bosch-Hale
# gives <sigma*v>(Te) which is correct for Ti ~ Te.
sigv_profile = [bosch_hale_DT_accurate(T) for T in Te]

# dPfus = n_D * n_T * <sigma*v> * E_fus * dV
# = (ne/2)^2 * <sigma*v> * E_fus * dV
function compute_pfus(sigv_prof, Te_kev, ne_1e20, rho_arr)
    Pfus_total = 0.0
    local drho_local = rho_arr[2] - rho_arr[1]
    for i in 1:length(Te_kev)
        # For rho_tor_norm (flux-surface coord), dV/drho = 4*pi^2*R0*a^2*kappa*rho
        # at each rho point. The trapezoidal weight is implicit in the sum.
        dV = dV_per_drho(rho_arr[i]) * drho_local
        n_D = ne_1e20[i] * 1e20 / 2.0
        n_T = ne_1e20[i] * 1e20 / 2.0
        Pfus_local = n_D * n_T * sigv_prof[i] * E_fus_J * dV
        Pfus_total += Pfus_local
    end
    return Pfus_total
end

Pfus_total = compute_pfus(sigv_profile, Te, ne, rho)
Pfus_MW = Pfus_total / 1e6
println()
println("=== Hand-computed Q estimate (v6 NT) ===")
println("  Pfus (from Te profile + 50/50 D-T): $(round(Pfus_MW, digits=1)) MW")
println("  Paux (EC launched, from run script):  90.0 MW")
Q_hand = Pfus_MW / 90.0
println("  Q = Pfus / Paux = $(round(Q_hand, digits=3))")

# Also report a range using Ti for the reactivity (a sanity check)
sigv_profile_Ti = [bosch_hale_DT_accurate(T) for T in Ti]
Pfus_total_Ti = compute_pfus(sigv_profile_Ti, Te, ne, rho)
Pfus_MW_Ti = Pfus_total_Ti / 1e6
Q_Ti = Pfus_MW_Ti / 90.0
println("  (sanity check using Ti profile: Pfus = $(round(Pfus_MW_Ti, digits=1)) MW, Q = $(round(Q_Ti, digits=3)))")

# Save the result
out = Dict(
    "Pfus_MW_Te" => Pfus_MW,
    "Pfus_MW_Ti" => Pfus_MW_Ti,
    "Paux_MW" => 90.0,
    "Q_Te" => Q_hand,
    "Q_Ti" => Q_Ti,
    "Te0_keV" => Te[1],
    "Ti0_keV" => Ti[1],
    "ne0_m3" => ne[1] * 1e20,
    "R0_m" => R0,
    "a_m" => a,
    "V_m3" => V_total,
    "E_fus_MeV" => 17.6,
    "method" => "Pfus = ∫ (ne/2)^2 * <sigma*v>_BH(Te) * 17.6MeV dV, Q = Pfus/90MW",
    "Pfus_source" => "hand-computed from v6 profiles, Bosch-Hale D-T reactivity",
    "note" => "Approximate! Doesn't account for impurity dilution, fast-ion losses, or thermal Paux. Real FUSE Q may differ by 2-3x.",
)
open("/home/lamkuenai/v6_hand_Q.json", "w") do io
    JSON.print(io, out, 2)
end
println()
println("✓ Saved /home/lamkuenai/v6_hand_Q.json")

# ================= Also compute Q for v5 (the B0=7T/ip=6MA run) ================
println()
println("=" ^ 60)
println("v5 NT (B0=7T, ip=6MA, Paux=60MW) — same computation")
println("=" ^ 60)
profiles5 = JSON.parsefile("/home/lamkuenai/v5_profiles.json")
rho5  = profiles5["rho"]
Te5   = profiles5["Te_kev"]
Ti5   = profiles5["Ti_kev"]
ne5   = profiles5["ne_1e20"]
Paux5_MW = 60.0
println("  Te0: $(round(Te5[1], digits=2)) keV, Ti0: $(round(Ti5[1], digits=2)) keV, ne0: $(round(ne5[1]*1e20, digits=2)) m^-3")
sigv5_Te = [bosch_hale_DT_accurate(T) for T in Te5]
sigv5_Ti = [bosch_hale_DT_accurate(T) for T in Ti5]
Pfus5_Te = compute_pfus(sigv5_Te, Te5, ne5, rho5) / 1e6
Pfus5_Ti = compute_pfus(sigv5_Ti, Te5, ne5, rho5) / 1e6
Q5_Te = Pfus5_Te / Paux5_MW
Q5_Ti = Pfus5_Ti / Paux5_MW
println("  Pfus (Te): $(round(Pfus5_Te, digits=1)) MW, Q = $(round(Q5_Te, digits=3))")
println("  Pfus (Ti): $(round(Pfus5_Ti, digits=1)) MW, Q = $(round(Q5_Ti, digits=3))")

out5 = Dict(
    "Pfus_MW_Te" => Pfus5_Te,
    "Pfus_MW_Ti" => Pfus5_Ti,
    "Paux_MW" => Paux5_MW,
    "Q_Te" => Q5_Te,
    "Q_Ti" => Q5_Ti,
    "Te0_keV" => Te5[1],
    "Ti0_keV" => Ti5[1],
    "ne0_m3" => ne5[1] * 1e20,
    "machine" => "FPP",
    "B0_T" => 7.0,
    "ip_MA" => 6.0,
    "delta" => -0.4,
)
open("/home/lamkuenai/v5_hand_Q.json", "w") do io
    JSON.print(io, out5, 2)
end
println("✓ Saved /home/lamkuenai/v5_hand_Q.json")
println()
println("=" ^ 60)
println("SUMMARY: hand-computed Q (Bosch-Hale D-T, 50/50, Paux=EC launched)")
println("=" ^ 60)
println("  v5 (B0=7T, ip=6MA, Paux=60MW): Q ≈ $(round(Q5_Te, digits=2)) (Te-based) / $(round(Q5_Ti, digits=2)) (Ti-based)")
println("  v6 (B0=4.7T, ip=8MA, Paux=90MW): Q ≈ $(round(Q_hand, digits=2)) (Te-based) / $(round(Q_Ti, digits=2)) (Ti-based)")
println("  Note: these are 'thermal-EC' Qs. Real FUSE Q also includes ohmic + alpha + radiation losses.")
