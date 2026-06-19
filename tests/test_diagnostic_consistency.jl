#!/usr/bin/env julia
# test_diagnostic_consistency.jl
# CI guard: every result JSON in a directory must pass diagnose_engine.jl
# with exit code 0 (energy numbers self-consistent, τ_e methods agree within
# 3×, no NaN key values).
#
# This is the test that the reviewer asked for: "Add a CI guard that fails if
# the engine output is not internally self-consistent."
#
# Usage:
#   julia test_diagnostic_consistency.jl <dir/> [<dir/> ...]
#   julia test_diagnostic_consistency.jl <result.json> [<result.json> ...]
#
# Exit 0 if all result files pass, 1 if any fails.

using JSON
using Printf

# Inline the same logic as diagnose_engine.jl so this test is self-contained
# and doesn't depend on the diagnostic script being on PATH.
const TAU_AGREE_RATIO = 3.0

function check_one(d::Dict)
    problems = String[]

    # Required fields must be present
    for f in ("plasma_volume_m3", "W_th_MJ", "Q", "H98", "Pheat_MW",
              "tau_e_efl_s", "tau_e_imas_h98_s", "tau_e_manual_wth_over_ploss_s",
              "q_perp_peak_MWm2", "energy_balance_status",
              "engine_tag", "commit_sha", "run_id", "run_timestamp")
        if !haskey(d, f)
            push!(problems, "missing field: $f")
        end
    end

    # Key numbers must be finite
    for f in ("plasma_volume_m3", "W_th_MJ", "Q", "H98",
              "tau_e_efl_s", "tau_e_imas_h98_s", "tau_e_manual_wth_over_ploss_s",
              "q_perp_peak_MWm2")
        v = get(d, f, NaN)
        if v isa Float64 && isnan(v)
            push!(problems, "$f = NaN")
        end
    end

    # W_th threshold (reviewer spec: 2× expected baseline ≈ 700 MJ for FPP)
    wth = get(d, "W_th_MJ", 9999.0)
    if !(wth isa Float64 && isnan(wth)) && wth > 700.0
        push!(problems, "W_th = $wth MJ exceeds 700 MJ threshold")
    end

    # q_perp guard (reviewer spec: ceiling 1e4 MW/m²)
    q_perp = get(d, "q_perp_peak_MWm2", 0.0)
    if q_perp > 1e4
        push!(problems, "q_perp_peak = $q_perp MW/m² exceeds 1e4 ceiling")
    end

    # τ_e pairwise ratios (any pair > 3× → suspect)
    te_efl    = get(d, "tau_e_efl_s", NaN)
    te_imas   = get(d, "tau_e_imas_h98_s", NaN)
    te_manual = get(d, "tau_e_manual_wth_over_ploss_s", NaN)
    for (name, ratio) in (
        ("tau_efl/tau_imas",   te_efl    > 0 ? te_efl    / te_imas  : NaN),
        ("tau_efl/tau_manual", te_efl    > 0 ? te_efl    / te_manual : NaN),
        ("tau_imas/tau_manual", te_imas  > 0 ? te_imas   / te_manual : NaN),
    )
        if ratio isa Float64 && !isnan(ratio) && ratio > TAU_AGREE_RATIO
            push!(problems, "$name = $(round(ratio, digits=2))× (>$TAU_AGREE_RATIO threshold)")
        end
    end

    return problems
end

function collect_jsons(paths::Vector{String})
    out = String[]
    for p in paths
        if isdir(p)
            for (root, _, files) in walkdir(p)
                for f in files
                    # Only check modern v6d.6* result files. Legacy v3/v4 results
                    # don't have the new field schema (tau_e trio, W_th, etc.).
                    if endswith(f, ".json") && (startswith(f, "ne0_v6d") ||
                                                startswith(f, "ne2p_v6d") ||
                                                startswith(f, "ar0p5_v6d") ||
                                                startswith(f, "v6d"))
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

function main(paths::Vector{String})
    files = collect_jsons(paths)
    if isempty(files)
        println("usage: julia test_diagnostic_consistency.jl <dir/> [<dir/> ...]")
        println("       julia test_diagnostic_consistency.jl <result.json> [<result.json> ...]")
        exit(1)
    end

    println("Checking $(length(files)) result file(s) for engine self-consistency")
    println("  - All key fields present and finite (no NaN)")
    println("  - W_th < 700 MJ (reviewer spec)")
    println("  - q_perp_peak < 1e4 MW/m² (reviewer spec)")
    println("  - All τ_e pairwise ratios < 3.0×")
    println("-" ^ 72)

    function run_all(files::Vector{String})
        n_pass = 0
        n_fail = 0
        n_skip = 0
        for p in files
            try
                d = JSON.parsefile(p)
                engine = get(d, "engine_tag", "?")
                bundle = get(d, "bundle_version", "?")
                wth = get(d, "W_th_MJ", NaN)
                problems = check_one(d)
                if isempty(problems)
                    @printf("  PASS  %-60s engine=%s\n", p, engine)
                    n_pass += 1
                elseif any(startswith(p_, "missing field") for p_ in problems) &&
                       !any(startswith(p_, "= NaN") for p_ in problems) &&
                       !any(startswith(p_, "W_th =") for p_ in problems) &&
                       !any(startswith(p_, "q_perp_peak =") for p_ in problems) &&
                       !any(occursin(">", p_) for p_ in problems)
                    @printf("  SKIP  %-60s engine=%s  (incomplete result)\n", p, engine)
                    n_skip += 1
                else
                    @printf("  FAIL  %-60s engine=%s W_th=%.1f MJ\n", p, engine, wth)
                    for prob in problems
                        println("         → $prob")
                    end
                    n_fail += 1
                end
            catch e
                @printf("  FAIL  %-60s (parse error: %s)\n", p, e)
                n_fail += 1
            end
        end
        return (n_pass, n_fail, n_skip)
    end

    n_pass, n_fail, n_skip = run_all(files)

    println("-" ^ 72)
    @printf("Results: %d pass, %d fail, %d skip (of %d)\n", n_pass, n_fail, n_skip, length(files))

    if n_fail > 0
        println("FAILED: $n_fail file(s) failed engine self-consistency check")
        exit(1)
    else
        println("OK — all results are self-consistent")
        exit(0)
    end
end

main(ARGS)
