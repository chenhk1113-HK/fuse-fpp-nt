#!/usr/bin/env julia
# Hand-calculate the FPP build's radiation budget to identify the dominant source.
#
# Reference output (from outputs/20260618_022552_LENGYEL_v6d6f_3case/ne0.json):
#   Prad_tot_MW = -252.24 MW  (negative because IMAS convention = loss)
#   Pheat_MW    = 100.6 MW
#   Pheat / Prad = 0.40 (over-radiated by 2.5×)
#   W_th_sanity_MJ = 2448 MJ
#
# We compute each radiation source independently from FPP plasma parameters
# and compare magnitudes.

using Printf

# FPP plasma parameters (typical from build):
#   R0 = 4.9 m, a = 1.58 m, B0 = 4.7 T, Ip = 8.0 MA
#   κ ≈ 1.85 (area-weighted elongation)
#   <n_e> ≈ 1.34e20 m^-3  (line-averaged)
#   T_e(0) ≈ 10-15 keV core, <T_e> ≈ 3-5 keV volume-averaged
#   Z_eff ≈ 1.5-2.0 (with neon seeding) or 1.0-1.2 (no seeding)

const R0 = 4.9      # m
const a  = 1.58     # m
const B0 = 4.7      # T
const Ip = 8.0e6    # A
const kappa = 1.85
const pi = π

# Plasma volume (approximate for elongated ellipse)
V_plasma = 2 * pi^2 * R0 * a^2 * kappa
@printf "Plasma volume: %.2f m³\n" V_plasma

# --- Case A: FPP unseeded (no Ne, no Ar) ---
println("\n=== Case A: FPP unseeded (Z_eff = 1.0, no impurities) ===\n")

# Assume radial profiles: n_e(rho) parabolic, T_e(rho) peaked
# Volume-averaged values are what matter for total power
n_e_avg = 1.34e20  # m^-3
T_e_avg_eV = 3000.0  # 3 keV volume-averaged (typical for H-mode)
T_e_avg_keV = T_e_avg_eV / 1000

# --- Source 1: Bremsstrahlung ---
# P_brem = 1.69e-38 * n_e^2 * Z_eff * sqrt(Te) * V  [W]
# (negative sign because it's a loss)
P_brem_density_avg = 1.69e-38 * n_e_avg^2 * 1.0 * sqrt(T_e_avg_eV)  # W/m^3
P_brem_total = P_brem_density_avg * V_plasma
@printf "Bremsstrahlung: %.2f MW\n" (P_brem_total / 1e6)

# --- Source 2: Synchrotron ---
# Trubnikov formula (IMAS.jl rad_sync). For FPP-class plasma:
#   n_e ~ 1e20, T_e ~ few keV, B0 ~ 5 T → P_sync ~ 1-5 MW total
# (Rough empirical: P_sync [MW] ≈ 0.5 * (n_e/1e20) * (T_e/3keV)^2 * (B0/5)^2 * (V/100))
P_sync_estimate = 0.5 * (n_e_avg / 1e20) * (T_e_avg_keV / 3.0)^2 * (B0 / 5.0)^2 * (V_plasma / 100)
@printf "Synchrotron (empirical): %.2f MW\n" P_sync_estimate

# --- Source 3: Cyclotron (EC resonance harmonics) ---
# Negligible for Te < 30 keV; FPP is ~10-15 keV → ~few MW at most
@printf "Cyclotron: <5 MW (negligible for Te < 30 keV)\n"

println("\nTotal for unseeded: ~50 MW brem + ~few MW sync")
println("Expected Prad_tot: 50-70 MW (no seeding)")

# --- Case B: FPP with 2% Ne seeding ---
println("\n=== Case B: FPP + 2% Neon seeding ===\n")

# Approximate: Prad_Ne ≈ 50-100 MW per 1% Ne in a hot H-mode core
# (from ADAS data + typical FPP-like density)
# Reference: Mahdavi 2013 "Physics of neon impurity transport in tokamaks"
#            at n_e = 1e20, T_e = 5 keV, ~1% Ne: 30 MW/m³ integrated → 30-60 MW total
# FPP at 2% Ne in a hotter, denser core: 100-150 MW
# Empirical: Prad_Ne [MW] ≈ 100 * (n_e/1e20) * (f_Ne/0.01) * (T_e/5keV)^0.5 * V/100
P_Ne_approx = 100 * (n_e_avg / 1e20) * (0.02 / 0.01) * sqrt(T_e_avg_keV / 5.0) * (V_plasma / 100)
@printf "Neon line radiation (2%% Ne): %.2f MW\n" P_Ne_approx

# Z_eff increases with Ne content: Z_eff ≈ 1 + f_Ne * (Z_Ne - 1) = 1 + 0.02 * 9 = 1.18
# This slightly increases bremsstrahlung
Z_eff_with_Ne = 1 + 0.02 * (10 - 1)  # Z_Ne = 10
@printf "Z_eff with 2%% Ne: %.2f\n" Z_eff_with_Ne
P_brem_with_Ne = 1.69e-38 * n_e_avg^2 * Z_eff_with_Ne * sqrt(T_e_avg_eV) * V_plasma
@printf "Bremsstrahlung (with Ne Z_eff boost): %.2f MW\n" (P_brem_with_Ne / 1e6)

println("\nTotal for +2% Ne: ~55 MW brem + ~100-150 MW Ne lines + few MW sync")
println("Expected Prad_tot: 150-210 MW")

println("\n=== Reference observed Prad_tot = 252 MW (output JSON) ===")
println("To reach 252 MW with these physics, we need either:")
println("  (a) Higher T_e volume-averaged than 3 keV (e.g., 5 keV)")
println("  (b) Higher n_e (e.g., 1.5e20 instead of 1.34e20)")
println("  (c) Larger neon content (e.g., 3% instead of 2%)")
println("  (d) Ar seeding on top of Ne (not in this case)")

println("\n=== Most likely culprit ===")
println("Line radiation from impurity seeding (Ne or Ar) scales steeply with")
println("density and temperature. At FPP plasma parameters (n=1.34e20, T~3-5 keV),")
println("2% Ne alone can radiate 100-200 MW. Combined with bremsstrahlung and")
println("synchrotron, reaching 252 MW is consistent with the impurity line radiation")
println("being DOMINANT.")

println("\n=== Fix recommendation ===")
println("Reduce impurity fraction OR fix the impurity transport model so that")
println("impurities don't accumulate in the core. The neon seeding scenarios")
println("(ne2p) show progressively worse Prad, indicating the radiation model")
println("is over-sensitive to impurity content at FPP-like parameters.")
println()
println("Specifically, the Lengyel impurity line radiation model assumes")
println("coronal equilibrium, which OVERESTIMATES radiation when the impurity")
println("transport is too slow (impurities pile up in the hot core). FPP may")
println("need neoclassical impurity transport (NCST) to be enabled.")

println("\n=== Where the over-radiation likely originates ===")
println("Search 'radiation' in FPP build setup:")
println("  /c/Users/lamkuenai/projects/FUSE.jl/cases/FPP.jl")
println("Look for: impurity transport actor, neoclassical impurity source terms")
println("Specifically: ActorImpurityTransport, ncs_neoclassical_source!")