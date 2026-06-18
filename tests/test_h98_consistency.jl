#!/usr/bin/env julia
# test_h98_consistency.jl — H98 consistency check (reviewer spec 2026-06-18).
#
# Compares canonical IPB98(y,2) τe prediction (tau_e_imas_h98_s) against
# the independent W_th/P_loss sanity value (tau_e_manual_wth_over_ploss_s).
# If the ratio exceeds 3x, marks the run as inconsistent.
#
# Usage:
#   julia test_h98_consistency.jl <result.json>
#   julia test_h98_consistency.jl <dir/>     (recursive *.json)
#
# Exit: 0 if all consistent or input missing, 1 if any inconsistent.

using JSON
using Printf

const DISCREPANCY_RATIO = parse(Float64, get(ENV, "H98_DISCREPANCY_RATIO", "3.0"))

function check_one(path::String)
    d = JSON.parsefile(path)
    tau_h98  = get(d, "tau_e_imas_h98_s", NaN)
    tau_wth  = get(d, "tau_e_manual_wth_over_ploss_s", NaN)
    h98      = get(d, "H98", NaN)
    h98_stat = get(d, "H98_status", "?")

    @printf("  %s\n", path)
    @printf("    H98=%.3f  H98_status=%s\n", isnan(h98) ? NaN : h98, h98_stat)
    @printf("    tau_e_imas_h98_s              = %.3f s\n", isnan(tau_h98) ? NaN : tau_h98)
    @printf("    tau_e_manual_wth_over_ploss_s = %.3f s\n", isnan(tau_wth) ? NaN : tau_wth)

    if isnan(tau_h98) || isnan(tau_wth) || tau_wth <= 0
        @printf("    SKIP (τe values missing or zero)\n")
        return :skip
    end
    ratio = tau_h98 / tau_wth
    @printf("    ratio tau_h98/tau_wth = %.2f (threshold %.1f)\n", ratio, DISCREPANCY_RATIO)
    if ratio > DISCREPANCY_RATIO || ratio < 1/DISCREPANCY_RATIO
        @printf("    FAIL: τe discrepancy > %.1fx (H98 number may be unreliable)\n", DISCREPANCY_RATIO)
        return :fail
    else
        @printf("    PASS\n")
        return :pass
    end
end

paths = ARGS
if isempty(paths)
    @printf("Usage: julia test_h98_consistency.jl <result.json> [<dir/> ...]\n")
    @printf("Env:  H98_DISCREPANCY_RATIO (default 3.0)\n")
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

@printf("Checking %d file(s) for H98 consistency (ratio > %.1f flags FAIL)\n",
        length(expanded), DISCREPANCY_RATIO)
results = [check_one(p) for p in expanded]
n_pass = count(==(:pass), results)
n_fail = count(==(:fail), results)
n_skip = count(==(:skip), results)

@printf("\nResults: %d pass, %d fail, %d skip (of %d)\n", n_pass, n_fail, n_skip, length(results))

if n_fail > 0
    @printf("FAILED: %d file(s) flagged as τe-inconsistent\n", n_fail)
    exit(1)
else
    @printf("OK\n")
    exit(0)
end