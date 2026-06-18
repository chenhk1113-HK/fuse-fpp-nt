#!/usr/bin/env julia
# F3 static analysis — does the F3 fix actually fix anything?
#
# Original F3 claim (commit f63b418):
#   "FPP build does NOT run ActorSOLBox by default. ActorDivertors then fails with
#    MethodError: no method matching setup_model(... sol1::IMAS.OpenFieldLine ...) "
#   "We invoke ActorSOLBox here so that ActorDivertors can find the SOL data in dd."
#
# Static check: read ActorDivertors._step to see what it actually needs.
# Source: FUSE.jl/src/actors/divertors/divertors_actor.jl:69
#   sol1 = IMAS.sol(eqt, dd.wall; levels=1)[:lfs][1]  # ActorDivertors CREATES sol1 ITSELF
#   ...
#   BoundaryPlasmaModels.setup_model(bpm, λ_omp, eqt, cp1d, cs, sol1; ...)
#
# Conclusion: ActorDivertors does NOT depend on ActorSOLBox output.
# It computes sol1 from dd.equilibrium and dd.wall directly.
# The original F3 rationale was incorrect.

println("=== F3 static analysis ===")
println()
println("Original F3 claim (commit f63b418):")
println("  FPP build doesn't run ActorSOLBox → ActorDivertors fails with")
println("  MethodError on setup_model because BPM expects sol1::OpenFieldLine")
println()
println("Static check result:")
println()
println("  Source: FUSE.jl/src/actors/divertors/divertors_actor.jl:61-89")
println()
println("    function _step(actor::ActorDivertors)")
println("        dd = actor.dd")
println("        eqt = dd.equilibrium.time_slice[]")
println("        cp1d = dd.core_profiles.profiles_1d[]")
println("        cs = dd.core_sources")
println()
println("        sol1 = IMAS.sol(eqt, dd.wall; levels=1)[:lfs][1]  ← CREATES sol1 ITSELF")
println("        Psol = IMAS.power_sol(dd.core_sources, cp1d)")
println("        λ_omp = IMAS.widthSOL_eich(eqt, Psol)")
println()
println("        for (i, strike_index) in enumerate(strike_indices)")
println("            BoundaryPlasmaModels.setup_model(bpm, λ_omp, eqt, cp1d, cs, sol1; ...)")
println()
println()
println("  ActorDivertors constructs sol1 = IMAS.sol(eqt, dd.wall; levels=1)[:lfs][1]")
println("  It does NOT read sol1 from any field ActorSOLBox populates.")
println()
println("  ActorSOLBox._finalize() (FUSE.jl/src/actors/sol/sol_box_actor.jl:307-326)")
println("    populates: dd.edge_profiles.profiles_1d[1] with ne_u, Te_u")
println("    does NOT populate any 'sol1' or OpenFieldLine field")
println()
println("Verdict: F3 fix is REDUNDANT.")
println("  - ActorSOLBox output is not used by ActorDivertors")
println("  - ActorDivertors can compute its own sol1 from dd.equilibrium + dd.wall")
println("  - The original MethodError theory was wrong")
println()
println("REAL root cause of ActorDivertors not running on FPP:")
println("  FPP.jl:54 sets δ = +0.6 (POSITIVE triangularity)")
println("  FPP's wall geometry is for PT, but the runner forces --delta -0.1 (NT)")
println("  → IMAS.sol() traces field lines expecting PT strike points, gets NT, fails")
println("  → OR: dd.wall not populated at all in the FPP build, so IMAS.sol() fails")
println()
println("Per user direction 2026-06-18: PT is ABANDONED.")
println("  Once PT is removed from the runner, F3 becomes moot:")
println("  - NT cases don't have the PT outline mismatch")
println("  - ActorDivertors will succeed (or fail for different reasons)")
println("  - The 24-line F3 fix can be removed without losing functionality")
println()
println("Recommendation:")
println("  REMOVE F3 fix (revert commit f63b418)")
println("  The original MethodError diagnosis was based on a false premise")
println("  (BPM.setup_model expecting sol1 from a populated field, when in fact")
println("   ActorDivertors creates sol1 itself via IMAS.sol())")
println()
println("Verification path forward:")
println("  1. Drop PT from runner (already done in Step 1 — runner is NT-only)")
println("  2. Drop F3 patch (it doesn't fix anything)")
println("  3. Run NT cases with F1+F2 fixes only")
println("  4. Verify ActorDivertors completes and populates model_specific_results")
println("  5. If it STILL fails, the issue is dd.wall or dd.equilibrium not being")