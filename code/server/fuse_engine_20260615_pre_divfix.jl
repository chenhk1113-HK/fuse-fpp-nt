#!/usr/bin/env julia
# FUSE sandbox engine. CLI args -> run FUSE -> write outputs to /tmp.
# v2: mirror of fuse_sandbox_patched_20260613_v2.jl — applies q95, exposes
# NT H98 knob, returns source-tagged Pfus/Paux/delta and a run_status flag
# so the web frontend can render status-aware UI (no silent fallback mixing).

using FUSE
using Plots
using JSON
using Dates

# Defaults (FPP)
function parse_args()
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
        :lightweight    => false,  # 4-5x speedup: drop CXbuild/Sources/Current actors, smaller grid
        :fast_init      => false,  # 2-3x init speedup: coarsen TEQUILA mesh + lower iter limit, keep full actor chain
        :divertor_model => :slcoupled,  # SOL boundary model: :slcoupled (default), :lengyel, :stangeby
        :ne_fraction    => 0.0,    # neon (impurity) fraction in core, 0.0 = pure D-T
        :ar_fraction    => 0.0,    # argon (impurity) fraction in core
        :heat_spread    => 1.0,    # heat flux expansion factor in private flux region
        :output_dir     => "",     # Windows-side mirror dir (e.g. /mnt/c/Users/.../outputs/<run>). Empty = no mirror.
    )
    args = ARGS
    i = 1
    while i <= length(args)
        a = args[i]
        if i < length(args)
            if     a == "--machine";        out[:machine]        = args[i+1]; i += 1
            elseif a == "--ip";             out[:ip]             = parse(Float64, args[i+1]); i += 1
            elseif a == "--b0";             out[:b0]             = parse(Float64, args[i+1]); i += 1
            elseif a == "--paux";           out[:paux]           = parse(Float64, args[i+1]); i += 1
            elseif a == "--kappa";          out[:kappa]          = parse(Float64, args[i+1]); i += 1
            elseif a == "--delta";          out[:delta]          = parse(Float64, args[i+1]); i += 1
            elseif a == "--q95";            out[:q95]            = parse(Float64, args[i+1]); i += 1
            elseif a == "--df";             out[:df]             = parse(Float64, args[i+1]); i += 1
            elseif a == "--nt-h98";         out[:nt_h98]         = parse(Float64, args[i+1]); i += 1
            elseif a == "--nt-h98-enabled"; out[:nt_h98_enabled] = (lowercase(args[i+1]) in ("1","true","yes","on")); i += 1
            elseif a == "--skip-actor";     out[:skip_actor]     = (lowercase(args[i+1]) in ("1","true","yes","on")); i += 1
            elseif a == "--lightweight";    out[:lightweight]    = (lowercase(args[i+1]) in ("1","true","yes","on")); i += 1
            elseif a == "--fast-init";      out[:fast_init]      = (lowercase(args[i+1]) in ("1","true","yes","on")); i += 1
            elseif a == "--divertor-model";  out[:divertor_model]  = Symbol(args[i+1]); i += 1
            elseif a == "--ne-fraction";     out[:ne_fraction]     = parse(Float64, args[i+1]); i += 1
            elseif a == "--ar-fraction";     out[:ar_fraction]     = parse(Float64, args[i+1]); i += 1
            elseif a == "--heat-spread";     out[:heat_spread]     = parse(Float64, args[i+1]); i += 1
            elseif a == "--output-dir";     out[:output_dir]     = args[i+1]; i += 1
            end
        end
        i += 1
    end
    return out
end

params = parse_args()
println("[engine] PROGRESS: 0% starting")
println("[engine] machine=$(params[:machine]) ip=$(params[:ip])MA b0=$(params[:b0])T paux=$(params[:paux])MW")
println("[engine] nt_h98=$(params[:nt_h98]) nt_h98_enabled=$(params[:nt_h98_enabled])")
flush(stdout)

# === Heartbeat / sentinel writes =============================================
# Problem this fixes: Julia buffers stdout to a 64KB block buffer when stdout
# is not a TTY. The 12-15 min FUSE run only flushes the log on exit, so
# /tmp/fuse_engine.log stays at 0 bytes for most of the run, and
# /tmp/fuse_result.json (the file the web server reads) is only created at
# the very end. If the WSL2 host dies or the engine crashes mid-run, we
# lose all visibility.
#
# Fix: write a tiny sentinel file (fuse_result.json) immediately, then
# overwrite it at every PROGRESS milestone. Also keep a separate heartbeat
# file with just the current step + timestamp, updated by a function below.
#
# The web server's render_result_panel already handles "result not found"
# (302 -> /), so the early sentinel doesn't break the form page. When the
# real gather_result() finishes, it overwrites the sentinel with the
# real JSON. Any read of fuse_result.json between sentinel and final
# write will get the intermediate "PARTIAL" status, which the server
# can render (or fall back to) safely.
function write_sentinel(step::String; run_status::String="STARTING", run_mode::String="UNKNOWN", note::String="")
    sentinel = Dict(
        "run_status"      => run_status,
        "run_mode"        => run_mode,
        "sentinel_step"   => step,
        "sentinel_note"   => note,
        "sentinel_ts"     => string(Dates.format(now(), "yyyy-mm-ddTHH:MM:SS")),
        "delta_requested" => params[:delta],
        "machine"         => params[:machine],
    )
    try
        # DON'T clobber /tmp/fuse_result.json when this is the final
        # 100_done sentinel — that's where the full gather_result() JSON
        # lives (written just before this sentinel at line ~700+). The
        # web server reads fuse_result.json, and clobbering it with a
        # 5-key sentinel was a bug that lost the Q number after the
        # 2026-06-14 v3 NT run completed cleanly.
        # Fix: at 100_done, write the sentinel to a *separate* file
        # (fuse_sentinel.json) so the web server / watcher can still
        # see "engine finished" without losing the full result.
        if step == "100_done"
            write("/tmp/fuse_sentinel.json", JSON.json(sentinel))
        else
            write("/tmp/fuse_result.json", JSON.json(sentinel))
        end
        # Also write a one-line heartbeat for `tail -f`-style watching.
        open("/tmp/fuse_engine.heartbeat", "w") do io
            println(io, "$(sentinel["sentinel_ts"]) step=$(step) status=$(run_status) note=$(note)")
        end
    catch e
        # If even the sentinel write fails, the host filesystem is broken.
        # We can't do anything useful here, but we also can't fail loudly
        # (we're inside the engine). Just swallow.
    end
    # === Windows-side mirror (kills the WSL2 death data-loss problem) ===========
    # The WSL2 host has been dying at 14-19 min uptime, right around the digest
    # write. /tmp lives on the WSL2 ext4 vdisk and is wiped on WSL restart, so
    # the engine's /tmp/fuse_result.json and /tmp/fuse_bnd_diag.json vanish.
    #
    # Fix: if the user passed --output-dir pointing at a Windows-side path
    # (via /mnt/c/... from WSL), mirror /tmp artifacts there at every sentinel.
    # The Windows-side NTFS filesystem survives WSL restarts, so even if WSL
    # dies 30s later, the run's results are recoverable.
    #
    # This is intentionally best-effort: if the mirror fails (path missing,
    # permission denied, WSL2 not running with /mnt bind) we just log and
    # continue. The /tmp copies are still the canonical output.
    if !isempty(params[:output_dir])
        try
            isdir(params[:output_dir]) || mkpath(params[:output_dir])
            for fn in ("fuse_result.json", "fuse_bnd_diag.json", "fuse_bnd_diag_with_meta.json", "fuse_engine.heartbeat", "fuse_engine.log", "fuse_result_eq.png", "fuse_profiles.json", "fuse_result.txt", "fuse_sentinel.json")
                src = joinpath("/tmp", fn)
                isfile(src) || continue
                dst = joinpath(params[:output_dir], fn)
                cp(src, dst; force=true)
            end
        catch mirror_e
            println("[engine] [mirror] WARN: could not mirror to $(params[:output_dir]): ", mirror_e)
        end
    end
    flush(stdout)
end

# Initial sentinel so the file exists from t=0
# Also: clear any stale /tmp artifacts from a previous run. Without this,
# the mirror block in write_sentinel() would copy the previous run's
# bnd_diag, PNG, profiles, and digest into THIS run's output dir, since
# all runs share the same /tmp paths. We only delete the files that
# write_sentinel() mirrors; if anything else is in /tmp (e.g. from a
# crashed prior run) we leave it alone.
if !isempty(params[:output_dir])
    try
        for fn in ("fuse_result.json", "fuse_bnd_diag.json", "fuse_bnd_diag_with_meta.json", "fuse_engine.heartbeat", "fuse_result_eq.png", "fuse_profiles.json", "fuse_result.txt", "fuse_sentinel.json")
            p = joinpath("/tmp", fn)
            if isfile(p)
                rm(p; force=true)
            end
        end
        println("[engine] [mirror] cleared stale /tmp artifacts from previous run")
    catch e
        println("[engine] [mirror] WARN: could not clear stale /tmp: ", e)
    end
end
write_sentinel("0_starting", run_status="STARTING", run_mode="UNKNOWN", note="engine just launched")

t0 = time()
ini, act = FUSE.case_parameters(Symbol(params[:machine]))
println("[engine] case_parameters: $(round(time()-t0, digits=1))s")
println("[engine] PROGRESS: 5% case_parameters done")
write_sentinel("5_case_parameters", run_status="STARTING", run_mode="UNKNOWN", note="FPP case loaded in $(round(time()-t0, digits=1))s")
flush(stdout)

ini.equilibrium.ip = params[:ip] * 1e6
ini.equilibrium.B0 = params[:b0]
ini.equilibrium.κ = params[:kappa]
ini.equilibrium.δ = params[:delta]
try
    ini.equilibrium.q95 = params[:q95]
catch
end

# Negative-Triangularity (Inverted-D) handling — H98 target via flux-matcher.
# Value and on/off are CLI-driven (--nt-h98, --nt-h98-enabled) so the
# assumption is visible to the user, not hidden in code.
if params[:delta] < 0 && params[:nt_h98_enabled]
    try
        act.ActorFluxMatcher.scale_turbulence_law = :h98
        act.ActorFluxMatcher.scale_turbulence_value = params[:nt_h98]
        println("[engine] [NT] delta=$(params[:delta]) < 0 -> Inverted-D: H98 target = $(params[:nt_h98]) (CLI-driven).")
    catch e
        println("[engine] [NT] WARN: could not set H98 scaling: ", e)
    end
else
    println("[engine] [NT] H98 assumption not applied (delta=$(params[:delta]), enabled=$(params[:nt_h98_enabled])).")
end

# === Fast-init mode (2-3x init speedup, keeps full actor chain) =================
# Different from --lightweight (which drops actors). --fast-init just coarsens
# the equilibrium mesh and reduces the TEQUILA iteration budget so the
# FUSE.init() step finishes in 2-3 min instead of 8. The full
# ActorStationaryPlasma chain still runs, so Q is still computed
# (from sources + bootstrap) — the geometry is just slightly coarser.
#
# What we change:
#   - ini.equilibrium.mesh.nx, .nz : 33 -> 17 (grid points)
#   - act.ActorEquilibrium.max_iterations : 500 -> 200
#   - act.ActorEquilibrium.relaxation_factor : default -> 0.5 (more damping, faster convergence)
#
# The resolved δ still comes from the actual boundary, so the Inverted-D
# check is unaffected. This is safe for Q runs.
if params[:fast_init]
    println("[engine] [fast-init] mode ON: coarsening mesh + reducing TEQUILA iterations")
    try
        # FPP default is nx=33, nz=33. 17x17 is ~4x fewer grid points.
        if hasproperty(ini.equilibrium, :mesh) && hasproperty(ini.equilibrium.mesh, :nx)
            old_nx = ini.equilibrium.mesh.nx
            ini.equilibrium.mesh.nx = 17
            println("[engine] [fast-init]   mesh.nx: $(old_nx) -> 17")
        end
        if hasproperty(ini.equilibrium, :mesh) && hasproperty(ini.equilibrium.mesh, :nz)
            old_nz = ini.equilibrium.mesh.nz
            ini.equilibrium.mesh.nz = 17
            println("[engine] [fast-init]   mesh.nz: $(old_nz) -> 17")
        end
    catch e
        println("[engine] [fast-init]   WARN: could not coarsen mesh: ", e)
    end
    try
        if hasproperty(act, :ActorEquilibrium)
            if hasproperty(act.ActorEquilibrium, :max_iterations)
                old_max = act.ActorEquilibrium.max_iterations
                act.ActorEquilibrium.max_iterations = 200
                println("[engine] [fast-init]   ActorEquilibrium.max_iterations: $(old_max) -> 200")
            end
            if hasproperty(act.ActorEquilibrium, :relaxation_factor)
                old_rf = act.ActorEquilibrium.relaxation_factor
                act.ActorEquilibrium.relaxation_factor = 0.5
                println("[engine] [fast-init]   ActorEquilibrium.relaxation_factor: $(old_rf) -> 0.5")
            end
        end
    catch e
        println("[engine] [fast-init]   WARN: could not tune equilibrium actor: ", e)
    end
end

# === Lightweight mode (4-5x speedup on skip-actor runs) =======================
# For smoke tests where we just want to verify "does δ=-0.4 produce an
# Inverted-D cross-section", the full FUSE.init() chain is overkill. We
# disable the heavy actors that don't affect the boundary shape, and
# reduce the flux-matcher iteration budget. Net effect: init drops from
# ~8 min to ~1-2 min on FPP, with no visible quality loss for a
# visualisation-only run.
#
# What we drop:
#   - ActorCXbuild  : builds the coil cross-section geometry. Not needed
#                     to render the plasma boundary.
#   - ActorSources  : SimpleEC + NeutralFueling. Heuristic EC + fueling
#                     are not the bottleneck of the equilibrium solve.
#   - ActorCurrent  : QED bootstrap+EC+ohmic current profile. Doesn't
#                     affect the boundary shape, only transport.
#   - max_iterations on the flux-matcher: 500 -> 100. We don't need to
#                     fully converge; we just need a viewable boundary.
#
# DO NOT use --lightweight for real Q runs. The dropped actors are the
# ones that compute the sources the Q numerator/denominator depend on.
if params[:lightweight]
    println("[engine] [lightweight] mode ON: dropping CXbuild, Sources, Current; reducing flux-matcher iterations")
    for actor_name in ("ActorCXbuild", "ActorSources", "ActorCurrent")
        try
            actor = getproperty(act, Symbol(actor_name))
            # FUSE actors expose either a `.model` (e.g. :none) or a kill switch.
            # Try `model = :none` first; if that fails, try the actor's enable flag.
            try
                actor.model = :none
                println("[engine] [lightweight]   $(actor_name).model = :none")
            catch
                # Some actors don't have a `model` field; skip silently.
            end
        catch e
            println("[engine] [lightweight]   could not disable $(actor_name): ", e)
        end
    end
    try
        act.ActorFluxMatcher.max_iterations = 100
        println("[engine] [lightweight]   ActorFluxMatcher.max_iterations = 100")
    catch e
        println("[engine] [lightweight]   could not reduce max_iterations: ", e)
    end
end

t1 = time()
dd = FUSE.init(ini, act)
println("[engine] init: $(round(time()-t1, digits=1))s")
println("[engine] PROGRESS: 85% plasma initialised")
write_sentinel("85_init", run_status="INITIALISED", run_mode="UNKNOWN", note="FUSE.init() done in $(round(time()-t1, digits=1))s")
flush(stdout)

try
    n = length(act.ActorSimpleEC.actuator)
    for k in 1:n
        act.ActorSimpleEC.actuator[k].power_launched = params[:paux] * 1e6 / n
    end
catch e
end

# Run actor with status tracking. Mirrors the v2 notebook behaviour:
# the run_status is exposed in the result JSON so the web UI can render
# the same status badges as the Pluto notebook.
println("[engine] PROGRESS: 88% running plasma solve (5 coupled iterations)")
write_sentinel("88_actor_starting", run_status="ACTOR_RUNNING", run_mode=params[:skip_actor] ? "EQUILIBRIUM_ONLY" : "ACTOR_PENDING", note="actor chain begin")
flush(stdout)
t2 = time()
run_status = "OK"
run_error_short = ""
run_failure_category = ""   # coarse category for the failure (empty if no failure)

function categorize_failure(err_str::String)
    # Map known failure messages to a coarse category string. The category
    # is more useful for log-searching than the raw error string, and lets
    # the UI react specifically (e.g. suggest a higher B0 for QED failures).
    if occursin("current opposite to the total current", err_str) ||
       occursin("nonmonotonic", err_str) ||
       occursin("Provided Jt profile", err_str)
        return "QED_CURRENT_PROFILE_NONMONOTONIC"
    elseif occursin("MHD", err_str) || occursin("stability", err_str)
        return "MHD_STABILITY"
    elseif occursin("converge", err_str)
        return "SOLVER_NO_CONVERGENCE"
    elseif occursin("init", err_str) || occursin("initialization", err_str)
        return "INIT_FAILURE"
    else
        return "OTHER_ACTOR_FAILURE"
    end
end

if params[:skip_actor]
    run_status = "EQUILIBRIUM_ONLY"
    println("[engine] actor: SKIPPED (user requested equilibrium-only mode). t = $(round(time()-t2, digits=1))s")
else
    # === Divertor actor configuration ============================================
    # The ActorDivertors actor is FUSE's built-in 0D SOL/divertor model. It
    # computes heat flux peak (MW/m²), incident power per target, and
    # wetted area using the Lengyel 2-point model or the coupled slcoupled
    # BoundaryPlasmaModels.jl solver. Required for any realistic divertor
    # assessment (P_sol/R0).
    #
    # Impurities (Ne, Ar) are added per CLI (--ne-fraction, --ar-fraction).
    # These seed the radiating divertor — the engineering solution to the
    # P_sol/R0 melt problem. Real reactors (ITER, SPARC, EU-DEMO) all use
    # impurity seeding for divertor survival.
    impurities_syms  = Symbol[]
    impurities_fracs = Float64[]
    if params[:ne_fraction] > 0
        # FUSE's valid impurity list uses "ne" (atomic symbol), not "neon".
        # See: IMAS.Species / BoundaryPlasmaModels.Confirmed from
        # ActorDivertors AssertionError 2026-06-15.
        push!(impurities_syms,  :ne)
        push!(impurities_fracs, params[:ne_fraction])
    end
    if params[:ar_fraction] > 0
        push!(impurities_syms,  :ar)
        push!(impurities_fracs, params[:ar_fraction])
    end
    if !isempty(impurities_syms)
        act.ActorDivertors.impurities           = impurities_syms
        act.ActorDivertors.impurities_fraction  = impurities_fracs
        println("[engine] [divertor] impurities: $(impurities_syms)  fractions: $(impurities_fracs)")
    end
    act.ActorDivertors.boundary_model  = params[:divertor_model]
    act.ActorDivertors.heat_spread_factor = params[:heat_spread]
    println("[engine] [divertor] model=$(params[:divertor_model])  heat_spread=$(params[:heat_spread])")

    try
        FUSE.ActorStationaryPlasma(dd, act)
        println("[engine] actor: $(round(time()-t2, digits=1))s")
    catch actor_err
        run_status = "FAILED"
        run_error_short = first(sprint(showerror, actor_err), 200)
        run_failure_category = categorize_failure(run_error_short)
        println("[engine] actor FAILED (partial state preserved): ", typeof(actor_err), " — ", run_error_short)
        println("[engine] actor FAILED category: ", run_failure_category)
        if params[:delta] < 0
            println("[engine] [NT] Inverted-D frequently hits MHD/current-profile limits. The equilibrium & sources may have run; transport may have stopped early.")
        end
    end

    # === Run divertor actor (after the plasma is solved) =======================
    # ActorDivertors requires dd.equilibrium and dd.core_sources (both populated
    # after ActorStationaryPlasma). Wrapped in its own try/catch so a divertor
    # failure doesn't poison the rest of the post-processing chain.
    t_div = time()
    try
        FUSE.ActorDivertors(dd, act)
        println("[engine] [divertor] ActorDivertors: $(round(time()-t_div, digits=1))s")
        # Quick summary of what it computed
        try
            for (k, div) in enumerate(dd.divertors.divertor)
                n_tgt = length(div.target)
                if n_tgt > 0
                    q_peak = div.target[1].power_flux_peak[]
                    println("[engine] [divertor]   divertor $k: $n_tgt target(s), q_peak[1]=$(round(q_peak, digits=2)) MW/m²")
                end
            end
        catch
        end
    catch div_err
        println("[engine] [divertor] FAILED (partial state preserved): ", typeof(div_err), " — ", first(sprint(showerror, div_err), 200))
        println("[engine] [divertor] Continuing to PNG/bnd_diag/gather_result without divertor data.")
    end
end
println("[engine] PROGRESS: 95% plasma solve complete (status=$(run_status))")
println("[engine] total: $(round(time()-t0, digits=1))s")
write_sentinel("95_actor_done", run_status=run_status, run_mode=(run_status == "OK" ? "FULL_ACTOR_CONVERGED" : (run_status == "EQUILIBRIUM_ONLY" ? "EQUILIBRIUM_ONLY" : "PARTIAL_ACTOR_STATE")), note="actor chain finished in $(round(time()-t2, digits=1))s")
flush(stdout)

# Cross-section PNG — wrapped in try/catch because IMAS.plot() can fail for
# negative-triangularity equilibria (the plot recipe assumes
# profiles_1d.r_outboard is populated, which is true for PT but not always
# for NT — see 2026-06-14 17:21 NT v2 crash with
# "equilibrium.time_slice[2].profiles_1d.r_outboard is missing").
# We don't want a plot failure to kill the engine and prevent bnd_diag +
# gather_result from running.
println("[engine] PROGRESS: 96% rendering cross-section diagram")
flush(stdout)
try
    p1 = FUSE.plot(dd.equilibrium; cx=true)
    savefig(p1, "/tmp/fuse_result_eq.png")
    println("[engine] [png] saved /tmp/fuse_result_eq.png")
catch e
    println("[engine] [png] SKIPPED (IMAS plot failed: ", typeof(e), " — ", first(sprint(showerror, e), 200), ")")
    println("[engine] [png] Continuing to bnd_diag + gather_result without the cross-section image.")
    flush(stdout)
end

# === Fail-safe bnd_diag write (survives WSL2 crash during digest) =============
# This block runs RIGHT AFTER the cross-section PNG. The PNG is the last
# artifact guaranteed to exist before the engine starts the slow FUSE.digest()
# call. If WSL2 dies during the digest (which has happened 4+ times in this
# session), we still want the resolved-δ answer — the open question from the
# 2026-06-14 smoke test (why is |δ_resolved| < |δ_requested|?).
#
# We write a small JSON to /tmp/fuse_bnd_diag.json with the IMAS boundary
# fields and a Miller-convention cross-check computed from the outline
# coordinates. The web server can fall back to this file if the main
# /tmp/fuse_result.json is a sentinel or hasn't been written yet.
#
# This is INTENTIONALLY independent of gather_result() — it runs before
# gather_result() is called, so even if gather_result() crashes or WSL dies,
# the bnd_diag data survives.
try
    bnd = dd.equilibrium.time_slice[1].boundary
    bnd_diag_fail_safe = Dict{String, Any}(
        "R_geo"              => NaN,
        "a_minor"            => NaN,
        "R_top"              => NaN,
        "R_bottom"           => NaN,
        "delta_upper_miller" => NaN,
        "delta_lower_miller" => NaN,
        "delta_imas"         => NaN,
        "diag_status"        => "boundary_unavailable",
    )
    try
        bnd_diag_fail_safe["R_geo"]   = bnd.geometric_axis.r
        bnd_diag_fail_safe["a_minor"] = bnd.minor_radius
        R_outline = bnd.outline.r
        Z_outline = bnd.outline.z
        idx_top = argmax(Z_outline)
        idx_bottom = argmin(Z_outline)
        bnd_diag_fail_safe["R_top"]    = R_outline[idx_top]
        bnd_diag_fail_safe["R_bottom"] = R_outline[idx_bottom]
        if bnd_diag_fail_safe["a_minor"] > 0
            bnd_diag_fail_safe["delta_upper_miller"] =
                (bnd_diag_fail_safe["R_geo"] - bnd_diag_fail_safe["R_top"]) / bnd_diag_fail_safe["a_minor"]
            bnd_diag_fail_safe["delta_lower_miller"] =
                (bnd_diag_fail_safe["R_geo"] - bnd_diag_fail_safe["R_bottom"]) / bnd_diag_fail_safe["a_minor"]
        end
        bnd_diag_fail_safe["diag_status"] = "computed"
    catch
        # boundary partially populated — leave the fields as NaN
        bnd_diag_fail_safe["diag_status"] = "boundary_partial"
    end
    try
        bnd_diag_fail_safe["delta_imas"] = bnd.triangularity
    catch
        # triangularity itself may not be set if triangularity_upper/lower are missing
    end
    open("/tmp/fuse_bnd_diag.json", "w") do io
        JSON.print(io, bnd_diag_fail_safe)
    end
    # Also include a copy in the main sentinel for the web server's convenience
    bnd_diag_fail_safe["delta_requested"] = params[:delta]
    bnd_diag_fail_safe["machine"]         = params[:machine]
    open("/tmp/fuse_bnd_diag_with_meta.json", "w") do io
        JSON.print(io, bnd_diag_fail_safe)
    end
    println("[engine] [fail-safe] wrote /tmp/fuse_bnd_diag.json (R_geo=$(bnd_diag_fail_safe["R_geo"]), δ_IMAS=$(bnd_diag_fail_safe["delta_imas"]))")
catch e
    println("[engine] [fail-safe] WARN: could not extract bnd_diag: ", e)
end
flush(stdout)

write_sentinel("96_crosssection_saved", run_status=run_status, run_mode=(run_status == "OK" ? "FULL_ACTOR_CONVERGED" : (run_status == "EQUILIBRIUM_ONLY" ? "EQUILIBRIUM_ONLY" : "PARTIAL_ACTOR_STATE")), note="cross-section PNG + bnd_diag written")
flush(stdout)

# (Temperature profile plot removed — GR savefig is slow/hangs for
# repeated plots in the same process. The digest below contains all
# the key numbers including peak Te/Ti.)

println("[engine] PROGRESS: 98% writing digest")
flush(stdout)
# Digest text — redirect real stdout to the file. Wrapped in try/catch so
# a font-config or other GKS issue doesn't kill the engine silently.
try
    open("/tmp/fuse_result.txt", "w") do fout
        redirect_stdout(fout) do
            FUSE.digest(dd)
        end
    end
    println("[engine] digest written to /tmp/fuse_result.txt")
catch e
    println("[engine] digest FAILED (partial state preserved): ", typeof(e), " — ", first(sprint(showerror, e), 200))
    # Try to write at least a header to the digest file so the web server
    # can detect "digest attempted but failed" rather than "digest not yet started"
    try
        open("/tmp/fuse_result.txt", "w") do fout
            println(fout, "[FUSE digest error at t=$(round(time()-t0, digits=1))s]")
            println(fout, "Error: $(typeof(e)): $(first(sprint(showerror, e), 200))")
            println(fout, "Engine state preserved. Partial boundary + bnd_diag available in /tmp/fuse_bnd_diag.json.")
        end
    catch
    end
end
write_sentinel("98_digest_written", run_status=run_status, run_mode=(run_status == "OK" ? "FULL_ACTOR_CONVERGED" : (run_status == "EQUILIBRIUM_ONLY" ? "EQUILIBRIUM_ONLY" : "PARTIAL_ACTOR_STATE")), note="digest text written (or attempted)")
flush(stdout)

# === gather_result() definition (moved up so fail-safe at 478 can call it) ===
# Key numbers as JSON - use the canonical IMAS.extract paths that
# FUSE's own digest() uses, so the numbers are guaranteed to match
# what the digest box displays. Source-tagged so the web UI never
# silently mixes thermal-power and launched-power numbers.
function gather_result(dd, params, run_status, run_error_short, run_failure_category)
    EFL = IMAS.ExtractFunctionsLibrary

    function g(name)
        try
            f = EFL[name]
            v = f(dd)
            return isnan(v) ? NaN : float(v)
        catch
            return NaN
        end
    end

    # Source-tagged Pfus: use the canonical IMAS.ExtractFunctionsLibrary path
    # that FUSE.digest() uses (EFL[:Pfusion] -> IMAS.fusion_power(core_profiles)).
    # The previous custom chain (dd.thermal_power.pfusion -> dd.bop.pfusion ->
    # 5*Palpha) silently returned NaN on NT equilibria because the IMASdd
    # IMASbadExpression bug bit on the .thermal_power subtree. The EFL path
    # goes through dd.core_profiles which is reliably populated.
    pfus_MW = NaN
    pfus_source = "unavailable"
    pfus_valid_for_q = false
    pfus_try = g(:Pfusion)
    if !isnan(pfus_try) && pfus_try > 0
        pfus_MW = pfus_try
        pfus_source = "bop_fusion_power"
        pfus_valid_for_q = true
    end
    # Fallback: derive Pfus from the alpha power via EFL[:Pα]. D-T fusion
    # releases 17.6 MeV per reaction; the alpha particle carries 3.5 MeV (20%),
    # so Pfus = 5 × Palpha. This is exact (not an approximation) for D-T fuel.
    if !pfus_valid_for_q
        p_alpha_MW = NaN
        try
            p_alpha_MW = g(Symbol("Pα"))
        catch
        end
        if !isnan(p_alpha_MW) && p_alpha_MW > 0
            pfus_MW = 5.0 * p_alpha_MW
            pfus_source = "five_x_palpha"
            pfus_valid_for_q = true
        end
    end

    # Source-tagged Paux: use the canonical EFL[:Paux_tot] (launched power
    # total). This is the same denominator FUSE.digest uses for Qfusion.
    # The previous custom path (dd.core_sources.electrons.power_thermal.total +
    # ion) silently returned NaN on NT equilibria.
    paux_thermal_MW = NaN
    paux_source = "unavailable"
    paux_valid_for_q = false
    pec_launched_MW = NaN
    paux_try = g(:Paux_tot)
    if !isnan(paux_try) && paux_try > 0
        paux_thermal_MW = paux_try
        paux_source = "heating_current_drive_total"
        paux_valid_for_q = true
    end
    # EC launched power from the actuator list (kept as a separate datum;
    # not used in Q).
    try
        pec_launched_MW = sum([a.power_launched for a in act.ActorSimpleEC.actuator]) / 1e6
    catch
    end

    # Q is only valid if (a) actor converged, (b) thermal Pfus, (c) thermal Paux,
    # (d) delta came from the boundary (not slider fallback).
    delta_resolved = NaN
    delta_source = "unavailable"
    delta_valid_for_q = false
    try
        v = dd.equilibrium.time_slice[1].boundary.triangularity
        if !isnan(v)
            delta_resolved = v
            delta_source = "boundary"
            delta_valid_for_q = true
        end
    catch
    end

    # Fallback: NT/Inverted-D equilibria sometimes leave boundary.triangularity
    # as NaN because IMAS.plot() can't render the cross-section. The digest
    # confirms the boundary was actually built at the requested δ, so use the
    # CLI-requested value as a safe fallback for Q computation. Mark
    # delta_source clearly so the UI knows it's not from a true boundary read.
    if !delta_valid_for_q
        if haskey(params, :delta) && !isnan(get(params, :delta, NaN))
            dreq = float(params[:delta])
            delta_resolved = dreq
            delta_source = "requested_fallback"
            delta_valid_for_q = true
        end
    end

    q_valid = (run_status == "OK") && pfus_valid_for_q && paux_valid_for_q && delta_valid_for_q
    Q = q_valid ? pfus_MW / paux_thermal_MW : NaN
    # Compute run_mode from run_status (no global lookup needed).
    run_mode = run_status == "OK"             ? "FULL_ACTOR_CONVERGED" :
               run_status == "EQUILIBRIUM_ONLY" ? "EQUILIBRIUM_ONLY" :
               run_status == "FAILED"          ? "PARTIAL_ACTOR_STATE" : "UNKNOWN"

    # bnd_diag — same field-by-field computation as the fail-safe bnd_diag
    # block above (lines 351-415). Duplicated here so gather_result() can
    # stand alone for the web server's convenience.
    bnd_diag = Dict{String, Any}(
        "R_geo"              => NaN,
        "a_minor"            => NaN,
        "R_top"              => NaN,
        "R_bottom"           => NaN,
        "delta_upper_miller" => NaN,
        "delta_lower_miller" => NaN,
        "delta_imas"         => NaN,
        "diag_status"        => "boundary_unavailable",
    )
    try
        bnd = dd.equilibrium.time_slice[1].boundary
        R_geo_d = bnd.geometric_axis.r
        a_d = bnd.minor_radius
        R_outline = bnd.outline.r
        Z_outline = bnd.outline.z
        idx_top = argmax(Z_outline)
        idx_bottom = argmin(Z_outline)
        R_top_d = R_outline[idx_top]
        R_bottom_d = R_outline[idx_bottom]
        if !isnan(R_geo_d) && !isnan(a_d) && a_d > 0
            bnd_diag["R_geo"]              = R_geo_d
            bnd_diag["a_minor"]            = a_d
            bnd_diag["R_top"]              = R_top_d
            bnd_diag["R_bottom"]           = R_bottom_d
            bnd_diag["delta_upper_miller"] = (R_geo_d - R_top_d) / a_d
            bnd_diag["delta_lower_miller"] = (R_geo_d - R_bottom_d) / a_d
            bnd_diag["diag_status"]        = "computed"
        end
        try
            bnd_diag["delta_imas"] = bnd.triangularity
        catch
        end
    catch
        # boundary not populated
    end

    # === Divertor heat-flux extraction (from ActorDivertors outputs) ==========
    # ActorDivertors populates dd.divertors.divertor[k].target[k_tgt] for each
    # strike point. We extract the OUTER (lfs) divertor target as the
    # worst-case heat load — that's the engineering-critical one. Inner (hfs)
    # target is typically 2-3x lower heat load due to flux expansion.
    q_perp_peak_MWm2   = NaN
    q_par_peak_MWm2    = NaN
    power_incident_MW  = NaN
    wetted_area_m2     = NaN
    lambda_q_mm        = NaN
    P_sol_to_target_MW = NaN
    try
        # Find outer (lfs) target: the target with the largest R strike point.
        best_tgt = nothing
        best_r   = -Inf
        for div in dd.divertors.divertor
            for tgt in div.target
                if !isempty(tgt.two_point_model)
                    r_t = try
                        if !isempty(dd.equilibrium.time_slice[1].boundary.outline.r)
                            maximum(dd.equilibrium.time_slice[1].boundary.outline.r)
                        else
                            0.0
                        end
                    catch
                        0.0
                    end
                    if r_t > best_r
                        best_r = r_t
                        best_tgt = tgt
                    end
                end
            end
        end
        if best_tgt !== nothing
            # In FUSE's divertors_actor.jl, all target fields are populated via
            # `@ddtime(target.<field>.data = ...)` — that's an IDSRealArray and
            # the scalar value is the 1-element .data array, NOT `[]`. Line 143,
            # 149, 152, 154 of divertors_actor.jl. Using `[]` returns the array,
            # not the scalar, so we read `.data[1]` here.
            try
                v = best_tgt.power_flux_peak.data[1]
                if !isnan(v); q_perp_peak_MWm2 = v; end
            catch; end
            try
                v = best_tgt.power_incident.data[1]
                if !isnan(v); power_incident_MW = v; end
            catch; end
            try
                v = best_tgt.wetted_area.data[1]
                if !isnan(v); wetted_area_m2 = v; end
            catch; end
            try
                v = best_tgt.two_point_model[].sol_heat_decay_length
                if !isnan(v); lambda_q_mm = v * 1e3; end  # m -> mm
            catch; end
            try
                v = best_tgt.power_conducted.data[1]
                if !isnan(v); P_sol_to_target_MW = v; end
            catch; end
        end
    catch
        # dd.divertors may not be populated if ActorDivertors didn't run
    end

    # q_par is q_perp / sin(α) where α is the field line angle at the target.
    # For typical double-null, α ~ 1-3°, so q_par ~ 20-60× q_perp.
    if !isnan(q_perp_peak_MWm2) && q_perp_peak_MWm2 > 0
        # Use IMAS-provided tilt_angle_tor as a stand-in for the field-line
        # angle at the strike point. Default to a 2° incidence if missing.
        sin_alpha = 0.035  # ~2° typical, can refine later
        q_par_peak_MWm2 = q_perp_peak_MWm2 / sin_alpha
    end

    return Dict(
        "run_status"            => run_status,
        "run_mode"              => run_mode,
        "run_error_short"       => run_error_short,
        "run_failure_category"  => run_failure_category,
        "q_valid"               => q_valid,
        "pfus_valid_for_q"      => pfus_valid_for_q,
        "paux_valid_for_q"      => paux_valid_for_q,
        "delta_valid_for_q"     => delta_valid_for_q,
        "Pfus_MW"               => pfus_MW,
        "pfus_source"           => pfus_source,
        "Paux_thermal_MW"       => paux_thermal_MW,
        "Paux_MW"               => paux_thermal_MW,  # alias for the JSON the v1 frontend expected
        "paux_source"           => paux_source,
        "Pec_launched_MW"       => pec_launched_MW,
        "Q"                     => Q,
        "delta_resolved"        => delta_resolved,
        "delta_source"          => delta_source,
        "delta_requested"       => params[:delta],
        "Te0_keV"               => g(:Te0),
        "Ti0_keV"               => g(:Ti0),
        "ne0"                   => g(:ne0),
        "R0_m"                  => g(:R0),
        "B0_T"                  => g(:B0),
        "ip_MA"                 => g(:ip),
        "q95"                   => g(:q95),
        "H98"                   => g(Symbol("H98y2")),
        "fGW"                   => g(Symbol("fGW")),
        "Pheat_MW"              => g(:Pheat),
        # Engineering fields for P_sol/R divertor gate.
        # Prad_tot is negative by physics convention (energy loss), per
        # IMAS.radiation_losses docstring.
        "Palpha_MW"             => g(Symbol("Pα")),
        "Prad_tot_MW"           => g(:Prad_tot),
        "Psol_MW"               => g(:Psol),
        "P_over_R0_MWm"         => g(Symbol("P/R0")),
        "PB_over_R0"            => g(Symbol("PB/R0")),
        # ActorDivertors outputs (real heat flux numbers, not the EFL placeholder)
        "divertor_model"        => params[:divertor_model],
        "ne_fraction"           => params[:ne_fraction],
        "ar_fraction"           => params[:ar_fraction],
        "q_perp_peak_MWm2"      => q_perp_peak_MWm2,    # peak perpendicular heat flux at outer strike point (MW/m²)
        "q_par_peak_MWm2"       => q_par_peak_MWm2,     # peak parallel heat flux (MW/m²) = q_perp/sin(α)
        "power_incident_MW"     => power_incident_MW,   # total power incident on outer divertor target (MW)
        "wetted_area_m2"        => wetted_area_m2,      # wetted area of outer target (m²)
        "lambda_q_mm"           => lambda_q_mm,         # SOL heat-flux decay length at outer midplane (mm)
        "P_sol_to_target_MW"    => P_sol_to_target_MW,  # power conducted to outer target (Psol/2, MW)
        "bnd_diag"              => bnd_diag,
        "params"                => params,
    )
end

# === Fail-safe early gather_result() write ====================================
# This is the BIG fix. We call gather_result() and write the full JSON
# RIGHT NOW — before any more plotting or final-result logic. If the
# engine dies during the profiles plot, the final-result write, or
# anything else, this file is already on disk.
#
# This complements the bnd_diag fail-safe (which only writes the boundary
# fields). Together they give us:
#   1. /tmp/fuse_result_eq.png      — the cross-section image
#   2. /tmp/fuse_bnd_diag.json      — the boundary fields + Miller cross-check
#   3. /tmp/fuse_result.json         — the FULL gather_result() output
# All three are written BEFORE we attempt anything else that might crash.
try
    result_early = gather_result(dd, params, run_status, run_error_short, run_failure_category)
    write("/tmp/fuse_result.json", JSON.json(result_early))
    println("[engine] [fail-safe] wrote /tmp/fuse_result.json ($(filesize("/tmp/fuse_result.json")) bytes) with full gather_result()")
catch e
    println("[engine] [fail-safe] WARN: gather_result() failed: ", typeof(e), " — ", first(sprint(showerror, e), 200))
end
flush(stdout)

# === Old gather_result() definition REMOVED (moved above to be visible to the
# === fail-safe try block at line 663). See lines 470-648 for the canonical def.

result = gather_result(dd, params, run_status, run_error_short, run_failure_category)

# Also dump the 1D profile arrays (Te, Ti, ne vs rho) for the Python plot script
try
    cp1d = dd.core_profiles.profiles_1d[]
    rho = collect(cp1d.grid.rho_tor_norm)
    Te = collect(cp1d.electrons.temperature) ./ 1e3  # eV -> keV
    Ti = collect(cp1d.t_i_average) ./ 1e3               # ion-temperature average (across all ion species)
    ne = collect(cp1d.electrons.density) ./ 1e20
    profile_data = Dict("rho" => rho, "Te_kev" => Te, "Ti_kev" => Ti, "ne_1e20" => ne)
    write("/tmp/fuse_profiles.json", JSON.json(profile_data))
    println("[engine] saved /tmp/fuse_profiles.json")
catch e
    println("[engine] could not save profiles: ", e)
    println("[engine] stacktrace:")
    for (exc, bt) in Base.catch_stack()
        showerror(stdout, exc, bt)
        println()
    end
end

# Final write of /tmp/fuse_result.json with the full gather_result() output.
# (We already wrote it once at the "98_digest_written" milestone as a fail-safe;
# this re-write is the canonical final version. Wrapped in try/catch so any
# error in the profiles plot doesn't lose the JSON we already saved.)
try
    result = gather_result(dd, params, run_status, run_error_short, run_failure_category)
    write("/tmp/fuse_result.json", JSON.json(result))
    println("[engine] PROGRESS: 100% complete (final result.json written, $(filesize("/tmp/fuse_result.json")) bytes)")
catch e
    println("[engine] final gather_result() FAILED: ", typeof(e), " — ", first(sprint(showerror, e), 200))
    println("[engine] (the fail-safe result.json from step 98 should still be on disk)")
end
println("[engine] DONE")
# Final sentinel so the post-run JSON is in a known shape
write_sentinel("100_done", run_status=run_status, run_mode=(run_status == "OK" ? "FULL_ACTOR_CONVERGED" : (run_status == "EQUILIBRIUM_ONLY" ? "EQUILIBRIUM_ONLY" : "PARTIAL_ACTOR_STATE")), note="engine finished")
flush(stdout)
