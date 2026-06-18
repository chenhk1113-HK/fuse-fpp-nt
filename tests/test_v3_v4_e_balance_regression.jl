#!/usr/bin/env julia
# test_v3_v4_e_balance_regression.jl — regression guard (reviewer spec 2026-06-18).
#
# Compares v3 (Kr bulk, broken) and v4 (Ne bulk, fixed) result JSONs for the
# same case and asserts that energy_balance_status changed from MISMATCH
# → OK_APPROX. Prevents future regressions of the bulk-impurity fix.
#
# Usage:
#   julia test_v3_v4_e_balance_regression.jl <v3.json> <v4.json>
#   julia test_v3_v4_e_balance_regression.jl <dir/>     (auto-pairs by case name)

using JSON
using Printf

# Case suffixes v3 (Kr) vs v4 (Ne bulk)
const V3_TAG = "_v3"
const V4_TAG = "_v4_Ne_bulk"

function pair_in_dir(dir::String)
    pairs = Tuple{String,String}[]
    for f in readdir(dir)
        # Only consider JSON result files
        if !endswith(f, "_result.json"); continue; end
        if !occursin(V4_TAG, f); continue; end
        # Strip "_result.json" then strip V4_TAG → get stem
        base_no_result = replace(f, "_result.json" => "")
        base = replace(base_no_result, V4_TAG => "")
        v3 = joinpath(dir, base * V3_TAG * "_result.json")
        v4 = joinpath(dir, f)
        if isfile(v3)
            push!(pairs, (v3, v4))
        end
    end
    return pairs
end

function check_pair(v3_path::String, v4_path::String)
    v3 = JSON.parsefile(v3_path)
    v4 = JSON.parsefile(v4_path)
    e3 = get(v3, "energy_balance_status", "?")
    e4 = get(v4, "energy_balance_status", "?")
    p3 = abs(get(v3, "Prad_tot_MW", NaN))
    p4 = abs(get(v4, "Prad_tot_MW", NaN))
    h3 = get(v3, "Prad_tot_MW", NaN) != NaN ? abs(get(v3, "Prad_tot_MW", 0.0)) / max(get(v3, "Pheat_MW", 1.0), 1e-9) : NaN
    h4 = get(v4, "Prad_tot_MW", NaN) != NaN ? abs(get(v4, "Prad_tot_MW", 0.0)) / max(get(v4, "Pheat_MW", 1.0), 1e-9) : NaN

    @printf("  %s\n", basename(v4_path))
    @printf("    v3 (Kr):  E-balance=%-60s  |Prad|/Pheat=%.3f\n", e3, h3)
    @printf("    v4 (Ne):  E-balance=%-60s  |Prad|/Pheat=%.3f\n", e4, h4)

    ok_e_balance = startswith(e3, "MISMATCH") && startswith(e4, "OK")
    ok_prad = h4 < 0.5  # physical threshold: < 0.5 (i.e. < 50% of heating)
    ok = ok_e_balance && ok_prad
    if ok
        @printf("    PASS (E-balance went MISMATCH → OK, |Prad|/Pheat dropped to %.3f)\n", h4)
    else
        @printf("    FAIL: expected v3 MISMATCH + v4 OK + |Prad|/Pheat < 0.5\n")
    end
    return ok ? :pass : :fail
end

args = ARGS
if length(args) == 2
    pairs = [(args[1], args[2])]
elseif length(args) == 1 && isdir(args[1])
    pairs = pair_in_dir(args[1])
    if isempty(pairs)
        @printf("No v3/v4 pairs found in %s\n", args[1])
        exit(1)
    end
else
    @printf("Usage:\n")
    @printf("  julia test_v3_v4_e_balance_regression.jl <v3.json> <v4.json>\n")
    @printf("  julia test_v3_v4_e_balance_regression.jl <dir/>     (auto-pair by _v3/_v4_Ne_bulk)\n")
    exit(1)
end

@printf("Checking %d v3→v4 pair(s) for E-balance regression\n", length(pairs))
results = [check_pair(v3, v4) for (v3, v4) in pairs]
n_pass = count(==(:pass), results)
n_fail = count(==(:fail), results)
@printf("\nResults: %d pass, %d fail (of %d)\n", n_pass, n_fail, length(results))
exit(n_fail > 0 ? 1 : 0)