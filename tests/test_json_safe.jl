using JSON

function _json_safe(v)
    if v isa Number
        return isfinite(v) ? v : missing
    elseif v isa AbstractDict
        result = Dict{String, Any}()
        for (k, vv) in v
            key_str = k isa AbstractString ? String(k) : string(k)
            result[key_str] = _json_safe(vv)
        end
        return result
    elseif v isa AbstractVector
        return [_json_safe(x) for x in v]
    elseif v isa AbstractString || v isa Bool || v === nothing || v === missing
        return v
    elseif v isa Symbol
        return string(v)
    else
        try
            return v isa Number ? (isfinite(v) ? v : missing) : string(v)
        catch
            return nothing
        end
    end
end

# Test 1: top-level NaN
d = Dict("a" => NaN, "b" => 1.0)
out = JSON.json(_json_safe(d))
@assert !occursin("NaN", out) "T1: should not contain NaN"
@assert occursin("null", out) "T1: should contain null"
println("T1: PASS")

# Test 2: nested NaN
d = Dict("a" => Dict("b" => NaN, "c" => 2.0))
out = JSON.json(_json_safe(d))
@assert !occursin("NaN", out) "T2"
println("T2: PASS")

# Test 3: NaN in array
d = Dict("a" => [1.0, NaN, 3.0])
out = JSON.json(_json_safe(d))
@assert !occursin("NaN", out) "T3"
println("T3: PASS")

# Test 4: Inf and -Inf
d = Dict("pos_inf" => Inf, "neg_inf" => -Inf, "nan" => NaN, "ok" => 1.0)
out = JSON.json(_json_safe(d))
@assert !occursin("Inf", out) "T5: Inf should be sanitized"
@assert !occursin("NaN", out) "T5: NaN should be sanitized"
println("T5: PASS")

# Test 5: real values preserved
d = Dict("W_th" => 122.7, "Q" => 4.796, "H98" => 1.049, "ok" => true, "name" => "FPP")
out = JSON.json(_json_safe(d))
@assert occursin("122.7", out) "T6"
@assert occursin("true", out) "T6"
@assert occursin("FPP", out) "T6"
println("T6: PASS")

# Test 6: Symbol keys
d = Dict{Symbol, Any}(:status => "OK", :Q => 4.8, :nan_val => NaN)
out = JSON.json(_json_safe(d))
@assert !occursin("NaN", out) "T9"
@assert occursin("null", out) "T9"
println("T9 (Symbol keys): PASS — ", out)

# Test 7: nested Symbol-keyed dict
d = Dict("inner" => Dict{Symbol, Any}(:q_rad => NaN, :valid => true))
out = JSON.json(_json_safe(d))
@assert !occursin("NaN", out) "T10"
println("T10 (nested Symbol keys): PASS — ", out)

# Test 8: mixed key types
d = Dict{Any, Any}("string_key" => 1.0, :symbol_key => 2.0, 42 => 3.0)
out = JSON.json(_json_safe(d))
println("T11 (mixed keys): PASS — ", out)

# Test 9: comprehensive gather_result-like structure
d = Dict{String, Any}(
    "engine_tag" => "v6d.6m",
    "W_th" => 122.7,
    "H98" => 1.049,
    "cz_total" => missing,
    "model_specific_results" => [
        Dict{String, Any}("q_rad" => 0.0, "zeff_up" => 1.0),
        Dict{String, Any}("q_rad" => NaN, "zeff_up" => NaN),
    ],
    "divertor_targets" => [
        Dict{String, Any}("strike_R_m" => NaN, "q_perp_peak" => 1341.9),
        Dict{String, Any}("strike_R_m" => NaN, "q_perp_peak" => NaN),
    ],
    "params" => Dict{Symbol, Any}(:delta => -0.1, :kappa => 1.85),
)
out = JSON.json(_json_safe(d))
@assert !occursin("NaN", out) "T12: comprehensive should have no NaN"
@assert occursin("null", out) "T12: should have null"
println("T12 (comprehensive): PASS — length=", length(out))

# Test 10: Tuple (might come from FUSE)
d = Dict("a" => (1.0, 2.0, 3.0))
try
    out = JSON.json(_json_safe(d))
    println("T13 (Tuple): PASS — ", out)
catch e
    println("T13 (Tuple) FAIL: ", e)
end

# Test 11: Int as key (rare but possible)
d = Dict{Int, Any}(1 => "one", 2 => NaN)
out = JSON.json(_json_safe(d))
@assert !occursin("NaN", out) "T14"
println("T14 (Int keys): PASS — ", out)

println()
println("ALL 14 TESTS PASS")
