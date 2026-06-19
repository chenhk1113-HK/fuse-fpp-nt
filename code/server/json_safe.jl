# json_safe.jl
# v6d.6o (2026-06-19): Extracted _json_safe helper into a standalone module
# so it can be:
#   1. included from fuse_engine.jl (the engine)
#   2. unit-tested in isolation (tests/test_json_safe.jl)
#   3. reused by future tools (Python wrappers, downstream consumers)
#
# The helper walks any nested Dict/Vector structure and converts non-finite
# numbers (NaN, +Inf, -Inf) to `missing` (which JSON.json writes as `null`).
# Symbol keys in FUSE-internal dicts are coerced to String uniformly so the
# JSON layer never crashes on Symbol→String conversion.
#
# Test cases live in tests/test_json_safe.jl (14 cases, 14/14 PASS).
function _json_safe(v)
    if v isa Number
        return isfinite(v) ? v : missing
    elseif v isa AbstractDict
        # FUSE-internal dicts sometimes have Symbol keys; JSON.json can't
        # serialize those, so convert to String uniformly. Non-finite values
        # anywhere in the tree become missing (which JSON.json writes as null).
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
        return string(v)  # JSON has no Symbol — serialize as string
    else
        # Unknown type — try to convert to a JSON-safe representation
        try
            return v isa Number ? (isfinite(v) ? v : missing) : string(v)
        catch
            return nothing
        end
    end
end
