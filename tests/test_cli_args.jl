#!/usr/bin/env julia
# test_cli_args.jl
# Unit tests for the v6d.6o queue-based CLI parser refactor.
#
# The parser lives inside fuse_engine.jl as a const + function, so we test it
# by extracting just that block into a test fixture and running the parse
# function on a controlled ARGS vector.
#
# Tests:
#   T1: empty ARGS → all defaults
#   T2: --paux 150.0 → paux=150
#   T3: --delta -0.1 → delta=-0.1 (NT)
#   T4: --divertor-model lengyel → :lengyel
#   T5: --nt-h98-enabled 0 → false
#   T6: --nt-h98-enabled TRUE → true (case-insensitive)
#   T7: --nt-h98-enabled 1 → true
#   T8: --bulk-impurity Ne → :Ne
#   T9: multiple flags in arbitrary order
#   T10: --paux 150.0 --delta -0.1 --ne-fraction 0.02 (3 flags)
#   T11: --paux abc (invalid float) → throws
#   T12: --bogus-flag → throws unknown flag
#   T13: --paux (no value, end of args) → throws
#   T14: ARGS with only the flag (--paux) → throws
#   T15: --paux 100 --paux 200 (last value wins, queue discipline)
#   T16: --output-dir /tmp/foo → "/tmp/foo"
#   T17: --fast-init TRUE → true (case-insensitive bool)
#   T18: --ar-fraction 0.05 → 0.05
#   T19: --ne-fraction 0.0 --ar-fraction 0.0 (both zero OK)
#   T20: --heat-spread 0.05 → 0.05
#   T21: --b0 4.7 --ip 8.0 (order-independent, same as v6d.6m)
#   T22: --q95 3.5 (preserved from old parser)
#   T23: --df 0.5 (preserved from old parser)
#   T24: --kappa 1.85 (preserved from old parser)
#   T25: end-to-end FPP-NT case: --machine FPP --ip 8.0 --b0 4.7 --paux 90 --delta -0.1 --kappa 1.85 --bulk-impurity Ne --divertor-model lengyel --heat-spread 0.05 --nt-h98 1.25 --nt-h98-enabled 1 --fast-init

using Test

# Test fixture: copy of the FLAG_TABLE + parse_args from fuse_engine.jl
const FLAG_TABLE = Dict{String, Tuple{Symbol, Symbol, Function}}(
    ["--machine"        => (:machine,        :str,    identity),
     "--ip"             => (:ip,             :float,  s -> parse(Float64, s)),
     "--b0"             => (:b0,             :float,  s -> parse(Float64, s)),
     "--paux"           => (:paux,           :float,  s -> parse(Float64, s)),
     "--kappa"          => (:kappa,          :float,  s -> parse(Float64, s)),
     "--delta"          => (:delta,          :float,  s -> parse(Float64, s)),
     "--q95"            => (:q95,            :float,  s -> parse(Float64, s)),
     "--df"             => (:df,             :float,  s -> parse(Float64, s)),
     "--nt-h98"         => (:nt_h98,         :float,  s -> parse(Float64, s)),
     "--nt-h98-enabled" => (:nt_h98_enabled, :bool,   s -> lowercase(s) in ("1","true","yes","on")),
     "--skip-actor"     => (:skip_actor,     :bool,   s -> lowercase(s) in ("1","true","yes","on")),
     "--lightweight"    => (:lightweight,    :bool,   s -> lowercase(s) in ("1","true","yes","on")),
     "--fast-init"      => (:fast_init,      :bool,   s -> lowercase(s) in ("1","true","yes","on")),
     "--divertor-model" => (:divertor_model, :symbol, s -> Symbol(s)),
     "--ne-fraction"    => (:ne_fraction,    :float,  s -> parse(Float64, s)),
     "--ar-fraction"    => (:ar_fraction,    :float,  s -> parse(Float64, s)),
     "--bulk-impurity"  => (:bulk_impurity,  :symbol, s -> Symbol(s)),
     "--heat-spread"    => (:heat_spread,    :float,  s -> parse(Float64, s)),
     "--output-dir"     => (:output_dir,     :str,    identity)])

function parse_args_with(args::Vector{String})
    out = Dict(
        :machine        => "FPP",
        :ip             => 8.0,
        :b0             => 4.7,
        :paux           => 90.0,
        :kappa          => 1.85,
        :delta          => 0.5,
        :q95            => 3.5,
        :df             => 0.5,
        :nt_h98         => 1.25,
        :nt_h98_enabled => true,
        :skip_actor     => false,
        :lightweight    => false,
        :fast_init      => false,
        :divertor_model => :slcoupled,
        :ne_fraction    => 0.0,
        :ar_fraction    => 0.0,
        :bulk_impurity  => missing,
        :heat_spread    => 1.0,
        :output_dir     => "",
    )
    queue = copy(args)
    while !isempty(queue)
        token = popfirst!(queue)
        if haskey(FLAG_TABLE, token)
            (key, kind, parser) = FLAG_TABLE[token]
            if isempty(queue)
                error("[engine] CLI: flag $(token) requires a value but reached end of args")
            end
            value_str = popfirst!(queue)
            try
                out[key] = parser(value_str)
            catch e
                error("[engine] CLI: flag $(token) failed to parse value $(repr(value_str)) as $(kind): $(e)")
            end
        else
            error("[engine] CLI: unknown flag $(repr(token))")
        end
    end
    return out
end

@testset "v6d.6o CLI parser" begin
    # T1: empty ARGS
    d = parse_args_with(String[])
    @test d[:paux] == 90.0
    @test d[:machine] == "FPP"
    @test d[:divertor_model] == :slcoupled
    println("T1 (empty ARGS, defaults): PASS")

    # T2: --paux
    d = parse_args_with(["--paux", "150.0"])
    @test d[:paux] == 150.0
    println("T2 (--paux 150.0): PASS")

    # T3: --delta NT
    d = parse_args_with(["--delta", "-0.1"])
    @test d[:delta] == -0.1
    println("T3 (--delta -0.1): PASS")

    # T4: --divertor-model
    d = parse_args_with(["--divertor-model", "lengyel"])
    @test d[:divertor_model] == :lengyel
    println("T4 (--divertor-model lengyel): PASS")

    # T5: --nt-h98-enabled 0
    d = parse_args_with(["--nt-h98-enabled", "0"])
    @test d[:nt_h98_enabled] == false
    println("T5 (--nt-h98-enabled 0): PASS")

    # T6: --nt-h98-enabled TRUE (case-insensitive)
    d = parse_args_with(["--nt-h98-enabled", "TRUE"])
    @test d[:nt_h98_enabled] == true
    println("T6 (--nt-h98-enabled TRUE): PASS")

    # T7: --nt-h98-enabled 1
    d = parse_args_with(["--nt-h98-enabled", "1"])
    @test d[:nt_h98_enabled] == true
    println("T7 (--nt-h98-enabled 1): PASS")

    # T8: --bulk-impurity
    d = parse_args_with(["--bulk-impurity", "Ne"])
    @test d[:bulk_impurity] == :Ne
    println("T8 (--bulk-impurity Ne): PASS")

    # T9: multiple flags in arbitrary order
    d = parse_args_with(["--delta", "-0.3", "--paux", "120", "--b0", "5.0"])
    @test d[:delta] == -0.3
    @test d[:paux] == 120.0
    @test d[:b0] == 5.0
    println("T9 (3 flags, arbitrary order): PASS")

    # T10: 3 flags
    d = parse_args_with(["--paux", "150.0", "--delta", "-0.1", "--ne-fraction", "0.02"])
    @test d[:paux] == 150.0
    @test d[:delta] == -0.1
    @test d[:ne_fraction] == 0.02
    println("T10 (3 flags): PASS")

    # T11: invalid float
    @test_throws ErrorException parse_args_with(["--paux", "abc"])
    println("T11 (invalid float throws): PASS")

    # T12: unknown flag
    @test_throws ErrorException parse_args_with(["--bogus-flag", "value"])
    println("T12 (unknown flag throws): PASS")

    # T13: flag with no value at end of args
    @test_throws ErrorException parse_args_with(["--paux"])
    println("T13 (--paux alone throws): PASS")

    # T14: flag then unknown token (queue discipline)
    @test_throws ErrorException parse_args_with(["--paux", "--bogus"])
    println("T14 (--paux with no value then unknown): PASS")

    # T15: same flag twice — last wins
    d = parse_args_with(["--paux", "100", "--paux", "200"])
    @test d[:paux] == 200.0
    println("T15 (--paux repeated, last wins): PASS")

    # T16: --output-dir
    d = parse_args_with(["--output-dir", "/tmp/foo"])
    @test d[:output_dir] == "/tmp/foo"
    println("T16 (--output-dir): PASS")

    # T17: --fast-init TRUE
    d = parse_args_with(["--fast-init", "TRUE"])
    @test d[:fast_init] == true
    println("T17 (--fast-init TRUE): PASS")

    # T18: --ar-fraction
    d = parse_args_with(["--ar-fraction", "0.05"])
    @test d[:ar_fraction] == 0.05
    println("T18 (--ar-fraction 0.05): PASS")

    # T19: both zero
    d = parse_args_with(["--ne-fraction", "0.0", "--ar-fraction", "0.0"])
    @test d[:ne_fraction] == 0.0
    @test d[:ar_fraction] == 0.0
    println("T19 (both zero OK): PASS")

    # T20: --heat-spread
    d = parse_args_with(["--heat-spread", "0.05"])
    @test d[:heat_spread] == 0.05
    println("T20 (--heat-spread 0.05): PASS")

    # T21: --b0 and --ip
    d = parse_args_with(["--b0", "4.7", "--ip", "8.0"])
    @test d[:b0] == 4.7
    @test d[:ip] == 8.0
    println("T21 (--b0 + --ip, order-independent): PASS")

    # T22: --q95
    d = parse_args_with(["--q95", "3.5"])
    @test d[:q95] == 3.5
    println("T22 (--q95): PASS")

    # T23: --df
    d = parse_args_with(["--df", "0.5"])
    @test d[:df] == 0.5
    println("T23 (--df): PASS")

    # T24: --kappa
    d = parse_args_with(["--kappa", "1.85"])
    @test d[:kappa] == 1.85
    println("T24 (--kappa): PASS")

    # T25: end-to-end FPP-NT smoke (the v6d.6m smoke CLI, with --fast-init 1 explicit)
    # Note: v6d.6m ran with bare --fast-init which the old parser silently dropped
    # (i=13, length=13, so i < length(args) was false). v6d.6o requires explicit value.
    d = parse_args_with([
        "--machine", "FPP",
        "--ip", "8.0",
        "--b0", "4.7",
        "--paux", "90.0",
        "--delta", "-0.1",
        "--kappa", "1.85",
        "--bulk-impurity", "Ne",
        "--divertor-model", "lengyel",
        "--heat-spread", "0.05",
        "--nt-h98", "1.25",
        "--nt-h98-enabled", "1",
        "--fast-init", "0",  # explicit, not bare
    ])
    @test d[:machine] == "FPP"
    @test d[:ip] == 8.0
    @test d[:b0] == 4.7
    @test d[:paux] == 90.0
    @test d[:delta] == -0.1
    @test d[:kappa] == 1.85
    @test d[:bulk_impurity] == :Ne
    @test d[:divertor_model] == :lengyel
    @test d[:heat_spread] == 0.05
    @test d[:nt_h98] == 1.25
    @test d[:nt_h98_enabled] == true
    @test d[:fast_init] == false
    println("T25 (FPP-NT smoke, 13 flags, --fast-init 0 explicit): PASS")
end

println()
println("ALL TESTS PASS")
