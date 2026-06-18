#!/usr/bin/env julia
# test_wth_threshold.jl — W_th threshold guard (reviewer spec 2026-06-18).
#
# Fails if W_th > 2× expected baseline for the FPP case (~700 MJ).
# This catches the FPP core-profiles inflation bug if upstream data
# ever ships fixed-but-too-large W_th.
#
# Reads result JSON, checks W_th_MJ field (added in v6d.6j).
# Returns exit 0 if pass, 1 if fail.
#
# Usage:
#   julia test_wth_threshold.jl /path/to/result.json
#   julia test_wth_threshold.jl /path/to/v1.0.0/outputs/  (checks all 3 v4 result JSONs)
#
# Threshold rationale:
#   FPP-class machine with W_th ≈ 350 MJ is the design operating point.
#   At 2× baseline (700 MJ), the result is suspicious — likely a unit
#   bug or upstream data overcount (fast ions, alphas, etc).
#   Reviewer's threshold: 700 MJ (configured via WTH_THRESHOLD_MJ env var).

using JSON
using Printf

const WTH_THRESHOLD_MJ = parse(Float64, get(ENV, "WTH_THRESHOLD_MJ", "700.0"))

function check_one(path::String)
    d = JSON.parsefile(path)
    wth = get(d, "W_th_MJ", NaN)
    q   = get(d, "Q", NaN)
    h98 = get(d, "H98", NaN)
    bundle = get(d, "bundle_version", "?")
    engine = get(d, "engine_tag", "?")
    @printf("  %s\n", path)
    @printf("    bundle=%s  engine=%s  Q=%.3f  H98=%.3f  W_th=%.2f MJ (threshold %.0f MJ)\n",
            bundle, engine, q, isnan(h98) ? NaN : h98,
            isnan(wth) ? NaN : wth, WTH_THRESHOLD_MJ)
    if isnan(wth)
        @printf("    SKIP (W_th_MJ missing — engine too old?)\n")
        return :skip
    elseif wth > WTH_THRESHOLD_MJ
        @printf("    FAIL: W_th=%.2f MJ exceeds threshold %.0f MJ\n", wth, WTH_THRESHOLD_MJ)
        return :fail
    else
        @printf("    PASS\n")
        return :pass
    end
end

paths = ARGS
if isempty(paths)
    @printf("Usage: julia test_wth_threshold.jl <result.json> [<result.json> ...]\n")
    @printf("  Or:  julia test_wth_threshold.jl <dir/>   (recursively checks *.json)\n")
    @printf("Env:  WTH_THRESHOLD_MJ  default=700.0\n")
    exit(1)
end

# Expand directories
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

@printf("Checking %d file(s) against W_th threshold %.0f MJ\n", length(expanded), WTH_THRESHOLD_MJ)
results = [check_one(p) for p in expanded]
n_pass = count(==(:pass), results)
n_fail = count(==(:fail), results)
n_skip = count(==(:skip), results)

@printf("\nResults: %d pass, %d fail, %d skip (of %d)\n", n_pass, n_fail, n_skip, length(results))

if n_fail > 0
    @printf("FAILED: %d file(s) over W_th threshold\n", n_fail)
    exit(1)
else
    @printf("OK\n")
    exit(0)
end