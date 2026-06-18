#!/usr/bin/env julia
# diagnose_engine.jl — per-run diagnostic dump (reviewer spec 2026-06-18).
#
# Reads a v6d.6j+ result JSON and prints the τe trio + W_th + plasma_volume
# + divertor + H98 status summary. Use to debug upstream issues and to
# populate CI dashboards quickly.
#
# Usage:
#   julia diagnose_engine.jl <result.json>
#   julia diagnose_engine.jl <dir/>     (processes all *.json)

using JSON
using Printf

function diagnose(path::String)
    println("="^70)
    println("DIAGNOSTIC: $path")
    println("="^70)
    d = JSON.parsefile(path)

    # Provenance
    println("\n--- Provenance ---")
    for k in ("engine_tag", "commit_sha", "bundle_version", "run_id",
              "run_timestamp", "hostname", "julia_version")
        v = get(d, k, "MISSING")
        println("  $k = $v")
    end

    # τ_e trio
    println("\n--- τ_e trio ---")
    for k in ("tau_e_efl_s", "tau_e_imas_h98_s", "tau_e_manual_wth_over_ploss_s")
        v = get(d, k, NaN)
        if isnan(v)
            println("  $k = NaN (missing)")
        else
            println("  $k = $(round(v, digits=4)) s")
        end
    end

    # Stored energy + volume
    println("\n--- Stored energy + volume ---")
    wth = get(d, "W_th_MJ", NaN)
    vol = get(d, "plasma_volume_m3", NaN)
    println("  W_th_MJ = $(isnan(wth) ? "NaN" : round(wth, digits=2))")
    println("  plasma_volume_m3 = $(isnan(vol) ? "NaN" : round(vol, digits=2))")

    # H98
    println("\n--- H98 ---")
    println("  H98 = $(get(d, "H98", NaN))")
    println("  H98_status = $(get(d, "H98_status", "?"))")
    println("  H98_source = $(get(d, "H98_source", "?"))")

    # Energy balance
    println("\n--- Energy balance ---")
    println("  energy_balance_status = $(get(d, "energy_balance_status", "?"))")
    prad = get(d, "Prad_tot_MW", NaN)
    pheat = get(d, "Pheat_MW", NaN)
    if !isnan(prad) && !isnan(pheat) && pheat > 0
        ratio = abs(prad) / pheat
        println("  |Prad|/Pheat = $(round(ratio, digits=3))")
        if ratio > 1.0
            println("  ⚠  OVER-RADIATED (|Prad| > Pheat) — divertor claim requires q_rad")
        end
    end

    # Divertor
    println("\n--- Divertor ---")
    println("  divertor_status = $(get(d, "divertor_status", "?"))")
    println("  q_perp_peak_MWm2 = $(get(d, "q_perp_peak_MWm2", NaN))")
    println("  q_rad_MWm2 = $(get(d, "q_rad_MWm2", NaN))")
    println("  q_parallel_omp_MWm2 = $(get(d, "q_parallel_omp_MWm2", NaN))")
    println("  pt_guard_triggered = $(get(d, "pt_guard_triggered", "?"))")
    println("  optionB_r_outboard_used = $(get(d, "optionB_r_outboard_used", "?"))")
    if haskey(d, "optionB_r_outboard_sensitivity_band")
        println("  optionB sensitivity band = $(d["optionB_r_outboard_sensitivity_band"])")
    end

    # CI flags
    println("\n--- CI flags ---")
    n_pass = 0
    n_total = 0
    for (label, ok) in (
        ("q_perp within ceiling",       get(d, "q_perp_peak_MWm2", 1e9) < 1e4),
        ("|Prad|/Pheat physical",       !isnan(get(d, "Prad_tot_MW", NaN)) && abs(get(d, "Prad_tot_MW", 0.0)) / max(get(d, "Pheat_MW", 1.0), 1e-9) < 0.5),
        ("divertor_status OK",         get(d, "divertor_status", "") == "OK"),
        ("H98 finite",                  !isnan(get(d, "H98", NaN)) && get(d, "H98", 0.0) > 0),
    )
        sym = ok ? "✓" : "✗"
        println("  $sym $label")
        n_total += 1
        ok && (n_pass += 1)
    end
    println("\nCI score: $n_pass / $n_total")
    println()
end

paths = ARGS
if isempty(paths)
    println("Usage: julia diagnose_engine.jl <result.json> [<dir/> ...]")
    exit(1)
end

expanded = String[]
for p in paths
    if isdir(p)
        for (root, _, files) in walkdir(p)
            for f in files
                if endswith(f, ".json")
                    push!(expanded, joinpath(root, f))
                end
            end
        end
    else
        push!(expanded, p)
    end
end

for p in expanded
    diagnose(p)
end