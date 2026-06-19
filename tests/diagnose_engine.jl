#!/usr/bin/env julia
# diagnose_engine.jl
# Quick diagnostic for FPP build — prints the three τ_e values, W_th, plasma_volume.
# Use this to triage H98 / energy-balance discrepancies in seconds.
#
# Usage:
#   julia diagnose_engine.jl <path-to-result.json>
#   julia diagnose_engine.jl <dir>  (recursively finds *.json)
#
# Exits 0 if all values are finite and τ_e methods agree within 3×.
# Exits 1 if any value is NaN/missing.
# Exits 2 if τ_e methods disagree by more than 3×.

using JSON
using Printf

const TAU_AGREE_RATIO = 3.0  # reviewer spec: any pair within 3× is "consistent"

function diagnose(d::Dict)
    println("=" ^ 72)
    println("FPP ENGINE DIAGNOSTIC — v6d.6k-nanfix2+")
    println("=" ^ 72)

    # Provenance
    for f in ("engine_tag", "commit_sha", "bundle_version", "run_id", "run_timestamp")
        v = get(d, f, "MISSING")
        @printf("  %-25s : %s\n", f, v)
    end
    println("-" ^ 72)

    # Energy numbers
    println("ENERGY NUMBERS")
    @printf("  %-25s : %s\n", "plasma_volume_m3", fmt_float(get(d, "plasma_volume_m3", NaN)))
    @printf("  %-25s : %s\n", "W_th_MJ",          fmt_float(get(d, "W_th_MJ", NaN)))
    @printf("  %-25s : %s\n", "Pheat_MW",         fmt_float(get(d, "Pheat_MW", NaN)))
    @printf("  %-25s : %s\n", "Pfus_MW",          fmt_float(get(d, "Pfus_MW", NaN)))
    @printf("  %-25s : %s\n", "Q",                fmt_float(get(d, "Q", NaN)))
    println("-" ^ 72)

    # Three τ_e methods
    println("τ_e METHODS (the trio)")
    te_efl    = get(d, "tau_e_efl_s",                    NaN)
    te_imas   = get(d, "tau_e_imas_h98_s",               NaN)
    te_manual = get(d, "tau_e_manual_wth_over_ploss_s",  NaN)
    @printf("  %-25s : %.4f s\n", "tau_e_efl_s",                   te_efl)
    @printf("  %-25s : %.4f s\n", "tau_e_imas_h98_s",              te_imas)
    @printf("  %-25s : %.4f s\n", "tau_e_manual (W_th/P_loss)",    te_manual)
    println("-" ^ 72)

    # Pairwise ratios
    println("PAIRWISE RATIOS (must be < $(TAU_AGREE_RATIO).0 to be CONSISTENT)")
    r1 = te_efl  > 0 ? te_efl  / te_imas  : NaN
    r2 = te_efl  > 0 ? te_efl  / te_manual : NaN
    r3 = te_imas > 0 ? te_imas / te_manual : NaN
    @printf("  %-25s : %.3f\n", "tau_efl / tau_imas",  r1)
    @printf("  %-25s : %.3f\n", "tau_efl / tau_manual", r2)
    @printf("  %-25s : %.3f\n", "tau_imas / tau_manual", r3)
    println("-" ^ 72)

    # H98 verdict
    println("H98 VERDICT")
    h98 = get(d, "H98", NaN)
    h98_status = get(d, "H98_status", "MISSING")
    h98_source = get(d, "H98_source", "MISSING")
    @printf("  %-25s : %.4f\n", "H98", h98)
    @printf("  %-25s : %s\n",   "H98_status", h98_status)
    @printf("  %-25s : %s\n",   "H98_source", h98_source)
    println("-" ^ 72)

    # W_th threshold (reviewer spec: 2× expected baseline ≈ 700 MJ for FPP)
    wth = get(d, "W_th_MJ", NaN)
    if wth isa Float64 && !isnan(wth) && wth > 700.0
        println("  ✗ FAIL — W_th = $wth MJ exceeds 700 MJ threshold (cumulative-vs-dV bug?)")
        return 1
    end

    # Guards
    println("GUARDS")
    q_perp = get(d, "q_perp_peak_MWm2", NaN)
    pt_guard = get(d, "pt_guard_triggered", false)
    @printf("  %-25s : %.2f MW/m² (ceiling 1e4)\n", "q_perp_peak", q_perp)
    @printf("  %-25s : %s\n", "pt_guard_triggered", string(pt_guard))
    println("-" ^ 72)

    # Diagnostic fields
    println("DIAGNOSTIC FLAGS")
    for f in ("optionB_r_outboard_used", "stangeby_impurity_response_status",
              "cz_total", "energy_balance_status")
        v = get(d, f, "MISSING")
        @printf("  %-25s : %s\n", f, fmt_any(v))
    end
    println("=" ^ 72)

    # Verdicts
    println("VERDICTS")
    any_nan = any(isnan, (te_efl, te_imas, te_manual, h98, q_perp,
                          get(d, "W_th_MJ", NaN), get(d, "plasma_volume_m3", NaN)))
    if any_nan
        println("  ✗ FAIL — one or more key values are NaN (see fields above)")
        return 1
    end
    max_ratio = maximum(filter(!isnan, (r1, r2, r3)))
    if max_ratio > TAU_AGREE_RATIO
        println("  ✗ FAIL — τ_e methods disagree by $(round(max_ratio, digits=2))× (>$(TAU_AGREE_RATIO).0)")
        return 2
    end
    wth_for_verdict = get(d, "W_th_MJ", NaN)
    if wth_for_verdict isa Float64 && !isnan(wth_for_verdict) && wth_for_verdict > 700.0
        println("  ✗ FAIL — W_th = $(round(wth_for_verdict, digits=2)) MJ exceeds 700 MJ threshold")
        return 3
    end
    println("  ✓ PASS — energy numbers self-consistent, τ_e methods agree within $(round(max_ratio, digits=2))×")
    return 0
end

fmt_float(x) = isnan(x) ? "NaN" : @sprintf("%.4f", x)
fmt_any(x) = x === "MISSING" ? "MISSING" :
             x isa Float64 && isnan(x) ? "NaN" :
             x isa Bool ? string(x) :
             x isa AbstractString ? x :
             repr(x)

# Path expansion
function collect_jsons(paths::Vector{String})
    out = String[]
    for p in paths
        if isdir(p)
            for (root, _, files) in walkdir(p)
                for f in files
                    if endswith(f, ".json")
                        push!(out, joinpath(root, f))
                    end
                end
            end
        elseif isfile(p)
            push!(out, p)
        else
            @warn "skipping (not found): $p"
        end
    end
    return out
end

paths = collect_jsons(ARGS)
if isempty(paths)
    println("usage: julia diagnose_engine.jl <result.json> [<dir> ...]")
    exit(2)
end

function main(paths::Vector{String})
    worst = 0
    for p in paths
        println("\nFILE: $p")
        try
            d = JSON.parsefile(p)
            rc = diagnose(d)
            worst = max(worst, rc)
        catch e
            println("  ✗ could not parse: $e")
            worst = max(worst, 1)
        end
    end
    println("\nOverall exit: $worst")
    exit(worst)
end

main(paths)
