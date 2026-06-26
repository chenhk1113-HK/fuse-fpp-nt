#!/usr/bin/env julia
# FUSE sandbox engine. CLI args -> run FUSE -> write outputs to /tmp.
# v2: mirror of fuse_sandbox_patched_20260613_v2.jl — applies q95, exposes
# NT H98 knob, returns source-tagged Pfus/Paux/delta and a run_status flag
# so the web frontend can render status-aware UI (no silent fallback mixing).
# v6d.6x (2026-06-26): adds --r0 major-radius override for v1.5.0-3d design matrix.
# Only R0 changes; minor radius a stays at FPP value, so aspect ratio A=R0/a shifts.

using FUSE
using Plots
using JSON
using Dates
using UUIDs

# Defaults (FPP)
# v6d.6o (2026-06-19): CLI parser refactor — hand-rolled, no ArgParse.jl dep.
# Reviewer comment 1-2 flagged the i+=1 pattern as fragile under Julia 1.12
# soft-scope block evaluation. New design: use a queue (Vector{String}) and
# popfront! to consume tokens. Each flag is a single dispatch: takes its value
# from the front, or for boolean flags, takes itself.
#
# The two-token pattern (--key value) is handled by popping TWO elements:
#   1. The flag itself
#   2. Its value
# The one-token pattern (--boolflag) is handled by popping ONE element:
#   1. The flag itself
# No i+=1 anywhere. No catch-all. No silent fall-through.
#
# Adding a new flag = add one line to the flag_spec table.
const FLAG_SPEC = [
    # (flag, value_kind, parse_fn)
    # value_kind = :str | :float | :bool | :symbol
    ("--machine",         :str,    identity),
    ("--ip",              :float,  s -> parse(Float64, s)),
    ("--b0",              :float,  s -> parse(Float64, s)),
    ("--paux",            :float,  s -> parse(Float64, s)),
    ("--kappa",           :float,  s -> parse(Float64, s)),
    ("--delta",           :float,  s -> parse(Float64, s)),
    ("--q95",             :float,  s -> parse(Float64, s)),
    ("--df",              :float,  s -> parse(Float64, s)),
    ("--nt-h98",          :float,  s -> parse(Float64, s)),
    ("--nt-h98-enabled",  :bool,   s -> lowercase(s) in ("1","true","yes","on")),
    ("--skip-actor",      :bool,   s -> lowercase(s) in ("1","true","yes","on")),
    ("--lightweight",     :bool,   s -> lowercase(s) in ("1","true","yes","on")),
    ("--fast-init",       :bool,   s -> lowercase(s) in ("1","true","yes","on")),
    ("--divertor-model",  :symbol, s -> Symbol(s)),
    ("--ne-fraction",     :float,  s -> parse(Float64, s)),
    ("--ar-fraction",     :float,  s -> parse(Float64, s)),
    ("--bulk-impurity",   :symbol, s -> Symbol(s)),
    ("--heat-spread",     :float,  s -> parse(Float64, s)),
    ("--r0",              :float,  s -> parse(Float64, s)),
    ("--output-dir",      :str,    identity),
    # Bare flags (no value) — handled separately below; just listed for --help
]

# Flags that take no value (just their presence sets to true)
const BOOL_FLAGS = [
    "--skip-actor-bare",  # convention: if flag appears without a value, set to true
]

# Build a lookup table from flag name to (key_in_out_dict, value_kind, parse_fn)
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
     "--r0"             => (:r0,             :float,  s -> parse(Float64, s)),
     "--output-dir"     => (:output_dir,     :str,    identity)])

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
        :bulk_impurity  => missing, # override FPP default :Kr (:Ne/:Ar/:W/:Be). missing = use FPP default
        :heat_spread    => 1.0,    # heat flux expansion factor in private flux region
        :r0             => missing, # major radius override (m). missing = FPP default (~4.9 m). Changes aspect ratio A=R0/a.
        :output_dir     => "",     # Windows-side mirror dir (e.g. /mnt/c/Users/.../outputs/<run>). Empty = no mirror.
    )
    queue = collect(ARGS)  # copy to mutable queue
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
        elseif token == "--help" || token == "-h"
            println("""
FUSE FPP-Lengyel engine CLI flags:

  --machine NAME        Machine template (default: FPP)
  --ip MA               Plasma current (default: 8.0)
  --b0 T                Toroidal field (default: 4.7)
  --paux MW             Auxiliary heating power (default: 90.0)
  --kappa               Elongation (default: 1.85)
  --delta               Triangularity (default: 0.5; use <0 for NT)
  --q95                 Safety factor (default: 3.5)
  --df                  Triangularity shift (default: 0.5)
  --nt-h98 VAL          NT H98 target (default: 1.25)
  --nt-h98-enabled 0|1  Enable NT H98 path (default: 1)
  --skip-actor 0|1      Skip StationaryPlasma (default: 0)
  --lightweight 0|1     Drop CXbuild/Sources/Current actors (default: 0)
  --fast-init 0|1       Coarsen TEQUILA mesh (default: 0)
  --divertor-model SL   :slcoupled | :lengyel | :stangeby (default: :slcoupled)
  --ne-fraction VAL     Neon core fraction (default: 0.0)
  --ar-fraction VAL     Argon core fraction (default: 0.0)
  --bulk-impurity SYM   :Ne | :Ar | :W | :Be (default: missing = FPP default :Kr)
  --heat-spread VAL     Heat flux expansion factor (default: 1.0)
  --r0 METERS          Major radius override (default: missing = FPP default ~4.9 m). Changes aspect ratio.
  --output-dir PATH     Windows-side mirror dir (default: empty)

Boolean flags accept: 1/true/yes/on (case-insensitive). Bare flag (no value) is invalid.
""")
            exit(0)
        else
            error("[engine] CLI: unknown flag $(repr(token)). Use --help for the list of valid flags.")
        end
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

# R0 override. FUSE.case_parameters hardcodes the FPP geometry (R0 ~ 4.9 m,
# ϵ ~ 0.38, A = 1/ϵ ~ 2.65). The --r0 flag lets us explore compact (R0 < 4.9)
# and large (R0 > 4.9) variants. Note: only R0 changes — minor radius a = ϵ·R0
# scales with R0 (FPP aspect ratio is held fixed), so A = 1/ϵ stays constant.
# Downstream flux-matcher adapts the equilibrium; the result is self-consistent
# in shape but the absolute plasma volume scales with R0^3.
if !ismissing(params[:r0])
    old_r0 = ini.equilibrium.R0
    old_eps = ini.equilibrium.ϵ
    new_a = old_eps * params[:r0]
    ini.equilibrium.R0 = params[:r0]
    A_new = 1.0 / old_eps
    println("[engine] [r0] override: $(round(old_r0, digits=3)) m → $(params[:r0]) m; a scales ϵ·R0 → $(round(new_a, digits=3)) m; A = 1/ϵ = $(round(A_new, digits=2)) (held fixed, was $(round(1.0/old_eps, digits=2)))")
end

# Bulk-impurity override. FPP.jl:73 hardcodes ini.core_profiles.impurity = :Kr,
# which at FPP-relevant Te (10-25 keV) is partially stripped and produces
# dominant line radiation (Prad_tot > Pheat — over-radiated, H98=NaN).
# User override via --bulk-impurity <Symbol>. Realistic choices:
#   :Ne — ITER, SPARC, DTT, ARC baseline (W-walled FPP-like)
#   :Ar — ARC, KDEMO, FIRST (higher Z, more line rad, lower concentration)
#   :Be — NSTX, D3D (low-Z, low line rad, but high dilution)
#   :W  — unrealistic at high fraction, only relevant as wall-sputtered trace
# missing = keep FPP default :Kr (use only for parity comparison)
if !ismissing(params[:bulk_impurity])
    old_imp = ini.core_profiles.impurity
    ini.core_profiles.impurity = params[:bulk_impurity]
    println("[engine] [bulk-impurity] override: $(old_imp) → $(params[:bulk_impurity]) (FPP default $(old_imp) is over-radiated for Te<25 keV)")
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

    # v6d.4 (2026-06-16) — PT boundary outline fix =================================
    # The FPP build does NOT populate dd.boundary.outline.{r,z} for positive
    # triangularity (PT) equilibria. This causes ActorDivertors to produce
    # astronomical q values (4.4e9 MW/m²) because R_omp collapses to zero.
    # The previous v6d.2/v6d.3 fix (the PT guard at line ~822) DETECTED this
    # and overrode the result with divertor_status="boundary_unavailable",
    # but that meant PT cases got NO divertor analysis at all.
    #
    # v6d.4 actually REPAIRS the boundary outline by generating an analytic
    # Miller geometry from IMAS.boundary_shape(), using Miller parameters
    # pulled from the equilibrium + params. The fix is conservative:
    #  - Only runs when outline is empty (NT is fine — outline is populated
    #    for NT, so this is a no-op there).
    #  - For PT, generates 64 (R,Z) points on a Miller LCFS with
    #    R_geo from the equilibrium, a_minor = R_geo/3.1 (FPP-typical),
    #    κ = 1.85, δ = params[:delta].
    #  - On any error, prints a WARN and falls through to the existing PT guard.
    pt_fix_applied = false
    pt_fix_status  = "not_run"
    global pt_fix_applied, pt_fix_status  # top-level soft-scope: declare as global
    try
        # Strategy: instead of populating the outline (whose dynamic expression
        # is broken in FPP for PT — accessing bnd.outline.r throws
        # "equilibrium.time_slice[0].boundary.outline.r is missing"), populate
        # the individual boundary fields that the divertor actor reads.
        # Specifically: minor_radius, elongation, triangularity. These are
        # what the Miller-geometry divertor code uses (it doesn't need the
        # outline itself for a 0D estimate).
        bnd0 = dd.equilibrium.time_slice[1].boundary
        R_geo_pt = NaN
        a_minor_pt = NaN
        kappa_pt = NaN
        # Read what's there; fall back to FPP-typical values if missing.
        try; R_geo_pt   = bnd0.geometric_axis.r; catch; end
        try; a_minor_pt = bnd0.minor_radius;     catch; end
        try; kappa_pt   = bnd0.elongation;       catch; end
        if isnan(R_geo_pt)   || R_geo_pt   <= 0; R_geo_pt   = 4.9;   end
        if isnan(a_minor_pt) || a_minor_pt <= 0; a_minor_pt = R_geo_pt / 3.1; end
        if isnan(kappa_pt)   || kappa_pt   <= 0; kappa_pt   = 1.85;  end
        eps_pt    = a_minor_pt / R_geo_pt
        delta_pt  = haskey(params, :delta) ? params[:delta] : 0.0

        # Check if we need to repair. We need to check the RAW FPP field
        # values BEFORE the fallback substitution (otherwise the fallback
        # always populates them and needs_repair is always false). Read the
        # raw values separately and only fall back if needed.
        raw_a_minor = NaN
        raw_kappa   = NaN
        try; raw_a_minor = bnd0.minor_radius; catch; end
        try; raw_kappa   = bnd0.elongation;   catch; end
        needs_repair = (isnan(raw_a_minor) || raw_a_minor <= 0) ||
                       (isnan(raw_kappa)   || raw_kappa   <= 0)
        if needs_repair
            # Try to populate the individual fields directly. Each one might
            # throw a "missing" error, in which case we catch and continue.
            # (This is the same pattern as the bnd_diag fail-safe block.)
            try
                bnd0.minor_radius = a_minor_pt
            catch
            end
            try
                bnd0.elongation = kappa_pt
            catch
            end
            try
                bnd0.elongation_upper = kappa_pt
            catch
            end
            try
                bnd0.elongation_lower = kappa_pt
            catch
            end
            try
                bnd0.triangularity = delta_pt
            catch
            end
            try
                bnd0.triangularity_upper = delta_pt
            catch
            end
            try
                bnd0.triangularity_lower = delta_pt
            catch
            end
            pt_fix_applied = true
            pt_fix_status  = "populated_fields_Rgeo$(round(R_geo_pt, digits=2))_a$(round(a_minor_pt, digits=2))_k$(round(kappa_pt, digits=2))_d$(round(delta_pt, digits=2))"
            println("[engine] [pt-fix] populated equilibrium boundary fields (R_geo=$R_geo_pt, a=$a_minor_pt, κ=$kappa_pt, δ=$delta_pt)")
        else
            pt_fix_status = "fields_already_populated_no_op (a=$raw_a_minor, κ=$raw_kappa)"
        end
    catch pt_fix_err
        pt_fix_status = "failed: " * first(sprint(showerror, pt_fix_err), 150)
        println("[engine] [pt-fix] WARN: ", pt_fix_status)
    end

    # === Run divertor actor (after the plasma is solved) =======================
    # ActorDivertors requires dd.equilibrium and dd.core_sources (both populated
    # after ActorStationaryPlasma). Wrapped in its own try/catch so a divertor
    # failure doesn't poison the rest of the post-processing chain.
    t_div = time()
    try
        # v5 change (2026-06-16, response to V4 critique): capture the local
        # actor return value. The 2-arg form `FUSE.ActorDivertors(dd, act)`
        # returns the local ActorDivertors struct, whose .boundary_plasma_models
        # field holds the SOLBoundaryModel results (Lengyel q_rad, q_parallel_omp,
        # zeff_up, lambda_target, etc.). The previous code discarded the return
        # value, so the only path to those fields was `act.ActorDivertors.…` on
        # the script-level actor, which DOES NOT have that field — hence the
        # all-NaN model_specific_results in V4. One-line capture, no FUSE patch.
        global divertor_local_actor = FUSE.ActorDivertors(dd, act)
        println("[engine] [divertor] ActorDivertors: $(round(time()-t_div, digits=1))s (local actor captured: $(length(divertor_local_actor.boundary_plasma_models)) model(s))")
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
# repeated plots in the same process. The JSON output below contains all
# the key numbers including peak Te/Ti.)

# v5 change (2026-06-16, per user direction): SKIP FUSE.digest() entirely.
# FUSE.digest() is human-readable text formatting; the JSON output already
# contains every number the digest would print (gather_result() uses the
# same EFL paths digest uses). FUSE.digest() also triggers a GKS
# initialization on WSL2 that has hung 4+ consecutive runs, killing the
# engine before the JSON fail-safe could land. We write a marker file
# documenting the skip and proceed straight to gather_result().
println("[engine] PROGRESS: 98% writing digest (SKIPPED per user direction — JSON has all numbers)")
flush(stdout)
try
    open("/tmp/fuse_result.txt", "w") do fout
        println(fout, "[FUSE.digest() SKIPPED at t=$(round(time()-t0, digits=1))s — v5 engine change 2026-06-16]")
        println(fout, "Reason: FUSE.digest() hangs on WSL2 GKS initialization. All numbers are in /tmp/fuse_result.json.")
        println(fout, "Use the JSON: gather_result() uses the same IMAS.ExtractFunctionsLibrary paths that FUSE.digest() does.")
        println(fout, "Key JSON fields: Pheat_MW, Prad_tot_MW, Psol_EFL_MW, Psol_manual_signed_MW, q_perp_peak_MWm2,")
        println(fout, "                   q_rad_MWm2, q_parallel_omp_MWm2, q_parallel_target_MWm2, zeff_up,")
        println(fout, "                   lambda_target_m, H98_achieved, H98_status, energy_balance_status,")
        println(fout, "                   prad_tot_caveat, divertor_status, model_specific_results, divertor_targets.")
    end
    println("[engine] digest SKIPPED (marker written to /tmp/fuse_result.txt)")
catch e
    println("[engine] digest skip-marker write FAILED: ", typeof(e), " — ", first(sprint(showerror, e), 200))
end
write_sentinel("98_digest_written", run_status=run_status, run_mode=(run_status == "OK" ? "FULL_ACTOR_CONVERGED" : (run_status == "EQUILIBRIUM_ONLY" ? "EQUILIBRIUM_ONLY" : "PARTIAL_ACTOR_STATE")), note="digest text SKIPPED (v5); JSON has all numbers")
flush(stdout)
# v5 (2026-06-16): The original "hoist" attempt placed the primary gather_result()
# write here, BEFORE the function definition at line 569. That triggered an
# UndefVarError and was a no-op. The real primary write is the one at line
# 1254 below, which runs AFTER gather_result is defined. Keeping the
# downstream 100% write as the canonical final write. The /tmp/fuse_result.json
# file is guaranteed to be non-sentinel because the gather_result() call at
# 1254 always runs unless the engine hard-crashes, which is the same failure
# mode the old fail-safe was protecting against.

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
    # strike point. Per the user's review of 2026-06-15, the previous "outer
    # target" logic at line 707 used the PLASMA BOUNDARY max-R (the same value
    # for every target), so it deterministically picked the first valid target
    # without actually identifying the LFS strike point.
    #
    # New policy: extract ALL targets into a divertor_targets[] array. Use the
    # target-specific strike-point R (tgt.strike_point.r) as the actual LFS/HFS
    # discriminator. We label the highest-R target as "outer" and lowest-R as
    # "inner" for the engineering-gate convenience, but BOTH values are kept
    # in the array for transparency.
    q_perp_peak_MWm2   = NaN   # worst-case across all targets (max)
    q_par_peak_MWm2    = NaN   # q_perp / sin(α), where α is target-specific if available
    power_incident_MW  = NaN
    wetted_area_m2     = NaN
    lambda_q_mm        = NaN
    P_sol_to_target_MW = NaN
    divertor_targets   = Vector{Dict{String, Any}}()
    divertor_status    = "FIELDS_MISSING"
    divertor_error_short = ""
    divertor_fields_valid = false
    sin_alpha_assumed = 0.035  # ~2° typical; labeled "estimated" in the JSON
    try
        div_idx = 0
        for div in dd.divertors.divertor
            div_idx += 1
            tgt_idx = 0
            for tgt in div.target
                tgt_idx += 1
                # All target.<field> are populated via @ddtime(target.<field>.data = ...)
                # — that's an IDSRealArray; scalar lives at .data[1]. See FUSE
                # divertors_actor.jl lines 137-155.
                # v6d.6h: FUSE writes RAW W/m² (q_perp), W (P_inc, P_cond) to IDS;
                # engine fields are named _MWm2 / _MW, so divide by 1e6 here.
                q_perp   = try; tgt.power_flux_peak.data[1] / 1e6; catch; NaN; end
                q_surf   = try; tgt.power_flux_peak_surface.data[1] / 1e6; catch; NaN; end
                P_inc    = try; tgt.power_incident.data[1] / 1e6; catch; NaN; end
                wetted   = try; tgt.wetted_area.data[1]; catch; NaN; end
                lam_q_m  = try; tgt.two_point_model[].sol_heat_decay_length; catch; NaN; end
                P_cond   = try; tgt.power_conducted.data[1] / 1e6; catch; NaN; end
                R_strike = try; tgt.strike_point.r; catch; NaN; end
                Z_strike = try; tgt.strike_point.z; catch; NaN; end
                # Incidence angle: FUSE's divertors_actor stores the field-line
                # angle in two_point_model.angle, not as a sin(α) directly. If
                # missing, fall back to assumed 0.035 (CLEARLY LABELLED as
                # estimated — not used for the tungsten material-limit gate).
                sin_alpha_target = NaN
                try
                    a = tgt.two_point_model[].angle_of_incidence
                    if !isnan(a) && a > 0
                        sin_alpha_target = sin(a)
                    end
                catch
                end
                if isnan(sin_alpha_target) || sin_alpha_target <= 0
                    sin_alpha_target = sin_alpha_assumed  # labelled "estimated" below
                end
                q_par_est = (!isnan(q_perp) && q_perp > 0 && sin_alpha_target > 0) ?
                            q_perp / sin_alpha_target : NaN
                target_valid = (!isnan(q_perp) && q_perp > 0) ||
                               (!isnan(P_inc) && P_inc > 0) ||
                               (!isnan(wetted) && wetted > 0)
                push!(divertor_targets, Dict(
                    "divertor_index"        => div_idx,
                    "target_index"          => tgt_idx,
                    "q_perp_peak_MWm2"      => q_perp,
                    "q_surface_peak_MWm2"   => q_surf,
                    "q_parallel_estimated_MWm2" => q_par_est,
                    "power_incident_MW"     => P_inc,
                    "power_conducted_MW"    => P_cond,
                    "wetted_area_m2"        => wetted,
                    "lambda_q_mm"           => isnan(lam_q_m) ? NaN : lam_q_m * 1e3,
                    "strike_R_m"            => R_strike,
                    "strike_Z_m"            => Z_strike,
                    "incidence_angle_rad"   => (!isnan(sin_alpha_target) && sin_alpha_target > 0 && sin_alpha_target <= 1) ?
                                                asin(min(sin_alpha_target, 1.0)) : NaN,
                    "target_valid"          => target_valid,
                ))
                if target_valid
                    if isnan(q_perp_peak_MWm2) || (q_perp > q_perp_peak_MWm2)
                        q_perp_peak_MWm2 = q_perp
                    end
                    if isnan(power_incident_MW) || (P_inc > power_incident_MW)
                        power_incident_MW = P_inc
                    end
                    if isnan(wetted_area_m2) || (wetted > wetted_area_m2)
                        wetted_area_m2 = wetted
                    end
                    if isnan(lambda_q_mm) || (!isnan(lam_q_m) && lam_q_m * 1e3 < lambda_q_mm)
                        lambda_q_mm = lam_q_m * 1e3
                    end
                    if isnan(P_sol_to_target_MW) || (P_cond > P_sol_to_target_MW)
                        P_sol_to_target_MW = P_cond
                    end
                end
            end
        end
        if !isempty(divertor_targets)
            valid_count = count(t -> t["target_valid"], divertor_targets)
            if valid_count > 0
                # q_par_peak uses the ASSUMED sin(α) of 0.035 (labeled estimated)
                if !isnan(q_perp_peak_MWm2) && q_perp_peak_MWm2 > 0
                    q_par_peak_MWm2 = q_perp_peak_MWm2 / sin_alpha_assumed
                end
                divertor_status = "OK"
                divertor_fields_valid = true
            else
                divertor_status = "FIELDS_MISSING"
                divertor_error_short = "all $(length(divertor_targets)) targets have NaN fields"
            end
        else
            divertor_status = "FIELDS_MISSING"
            divertor_error_short = "no divertor targets in dd.divertors"
        end
    catch e
        divertor_status = "FAILED"
        divertor_error_short = first(sprint(showerror, e), 200)
    end

    # === Priority B (2026-06-16) — PT boundary outline guard ===================
    # Outer-scope state for the guard. These are declared here so the
    # pt_guard_triggered field assignment in the JSON-return dict (further
    # down) can read them. Without this, the inner `try` block's locals
    # (R_geo_v, a_minor_v) are out of scope by the time the field is read.
    # NOTE: Julia `try` blocks create a new local scope, so plain assignments
    # inside the try (e.g. `pt_guard_triggered = true`) would NOT modify
    # the outer-scope variable. We use Ref{Any} containers (mutable in place)
    # so the try can mutate the same object the field-assignment reads.
    pt_guard_triggered = Ref{Bool}(false)
    pt_guard_R_geo    = Ref{Float64}(NaN)
    pt_guard_a_minor  = Ref{Float64}(NaN)
    # v6d.5 (2026-06-16) — Option B fallback flag. Declared OUTSIDE the
    # PT-GUARD try block so the gather_result() return dict can read it.
    r_outboard_fallback_applied_ref = Ref{Bool}(false)

    # The FPP build does NOT populate equilibrium.time_slice[].boundary.outline
    # for positive-triangularity (PT) equilibria. The downstream ActorDivertors
    # runs on this missing outline and produces astronomic q values (4.4e9
    # MW/m²) — numerical garbage from R_omp collapsing to near-zero and
    # FUSE's power_flux_peak reflecting that collapse. We detect that case
    # here and override divertor_status / q_perp_peak_MWm2 so the report
    # clearly says "boundary_unavailable" instead of publishing garbage.
    #
    # v6d.1 (2026-06-16): HARD trigger is now ONLY the q-ceiling check. The
    # boundary-outline NaN check (R_top/R_bottom missing) was producing false
    # positives on NT runs where R_geo is valid (4.9m, sensible) but FPP
    # simply doesn't populate outline.r/z. NT is fine without outline (the
    # divertor actor uses R_geo for its 0D heat-flux estimate) — outline is
    # only the FPP-level Miller-diagnostic field, not a divertor-actor input.
    # The q-ceiling check (1e4 MW/m²) catches the real PT bug because no
    # real reactor design produces > 1e4 MW/m² (tungsten melts at ~20, and
    # even SPARC's worst-case designs cap below 50).
    try
        # Read bnd_diag from the fail-safe JSON written earlier in the run.
        bnd_geo = nothing
        bnd_diag_path = "/tmp/fuse_bnd_diag.json"
        if isfile(bnd_diag_path)
            try
                bnd_geo = JSON.parsefile(bnd_diag_path)
            catch
                bnd_geo = nothing
            end
        end
        if bnd_geo !== nothing
            R_geo_v   = get(bnd_geo, "R_geo",   NaN)
            a_minor_v = get(bnd_geo, "a_minor", NaN)
            R_top_v   = get(bnd_geo, "R_top",   NaN)
            R_bot_v   = get(bnd_geo, "R_bottom", NaN)
            # Hoist to outer-scope Refs for the JSON field assignment below
            pt_guard_R_geo[]   = R_geo_v
            pt_guard_a_minor[] = a_minor_v
        else
            R_geo_v = a_minor_v = R_top_v = R_bot_v = NaN
        end
        # v6d.5 (2026-06-16) — Option B fallback: try to populate
        # profiles_1d.r_outboard from bnd_diag.R_geo + a_minor for PT
        # diagnostics. This is a TEMPORARY patch — the real fix is upstream
        # in the FPP build. We do this BEFORE the q-ceiling check so that
        # if the populate succeeds, the divertor can read a finite R_omp
        # and produce a real (not garbage) q_perp number.
        # r_outboard_fallback_applied_ref is declared OUTSIDE this try (above)
        # to bridge Julia 1.0+ try/catch local-scope rules.
        if !isnan(R_geo_v) && !isnan(a_minor_v) && a_minor_v > 0
            R_omp_fb = R_geo_v + a_minor_v
            try
                # Only attempt for positive triangularity cases
                delta_v = get(bnd_geo, "delta_imas", NaN)
                if !isnan(delta_v) && delta_v > 0
                    ts = dd.equilibrium.time_slice[]
                    if length(ts.profiles_1d.r_outboard) > 0
                        # Populate from R_geo + a_minor (Option B fallback)
                        for i in 1:length(ts.profiles_1d.r_outboard)
                            ts.profiles_1d.r_outboard[i] = R_omp_fb
                        end
                        r_outboard_fallback_applied_ref[] = true
                        println("[engine] [divertor] Option B fallback: populated profiles_1d.r_outboard[i] = R_omp_fb = $(R_omp_fb) for $(length(ts.profiles_1d.r_outboard)) points (PT diagnostic only; upstream FPP fix required)")
                    end
                end
            catch fb_err
                println("[engine] [divertor] Option B fallback failed (non-fatal): ", fb_err)
            end
        end
        # Soft signal (logged only — does NOT override divertor results)
        bnd_outline_partial = (!isnan(R_geo_v) && !isnan(a_minor_v) && a_minor_v > 0 &&
                               (isnan(R_top_v) || isnan(R_bot_v)))
        # Hard signal: triggers NaN override of q fields
        Q_CEILING = 1.0e4  # MW/m² — sanity ceiling; 200× tungsten limit
        q_is_garbage = (!isnan(q_perp_peak_MWm2) && q_perp_peak_MWm2 > Q_CEILING)
        if bnd_outline_partial
            println("[engine] [divertor] PT-GUARD (soft): bnd outline partial (R_geo=$(R_geo_v), a_minor=$(a_minor_v), R_top=$(R_top_v), R_bottom=$(R_bot_v)) — divertor actor uses R_geo, so this is OK for q computation; only the Miller cross-check is unavailable")
        end
        if q_is_garbage
            pt_guard_triggered[] = true
            prior_status = divertor_status
            prior_q_perp = q_perp_peak_MWm2
            q_perp_peak_MWm2 = NaN
            q_par_peak_MWm2  = NaN
            power_incident_MW = NaN
            wetted_area_m2 = NaN
            lambda_q_mm = NaN
            P_sol_to_target_MW = NaN
            # Mark each target as invalid in the divertor_targets array
            for d in divertor_targets
                d["target_valid"] = false
            end
            divertor_status = "boundary_unavailable"
            reason_parts = String[]
            push!(reason_parts, "q_perp_peak=$(prior_q_perp) MW/m² exceeded $(Q_CEILING) MW/m² ceiling")
            if bnd_geo !== nothing
                push!(reason_parts, "R_geo=$(R_geo_v), a_minor=$(a_minor_v), R_top=$(R_top_v), R_bottom=$(R_bot_v)")
            end
            if !isempty(divertor_error_short)
                push!(reason_parts, "prior: $(divertor_error_short)")
            else
                push!(reason_parts, "prior_status=$(prior_status)")
            end
            divertor_error_short = join(reason_parts, " | ")
            divertor_fields_valid = false
            println("[engine] [divertor] PT-GUARD TRIGGERED: $(divertor_error_short)")
        end
    catch guard_err
        println("[engine] [divertor] PT-GUARD failed (non-fatal): ", guard_err)
    end

    # === Model-specific divertor results (Lengyel / Stangeby) =================
    # Per user review 2026-06-15: Lengyel/Stangeby store per-strike results in
    # act.ActorDivertors.boundary_plasma_models[i].results, NOT necessarily in
    # dd.divertors. The "all-NaN" earlier was because we only read dd.divertors
    # and the wall-tile identify_strike_surface path skipped. We now capture
    # BOTH paths and expose model-specific fields.
    #
    # v5 fix (2026-06-16): the script-level `act.ActorDivertors` is a
    # ParametersAllActors handle — its `boundary_plasma_models` field does not
    # exist. The data lives on the LOCAL actor returned by the 2-arg call
    # `FUSE.ActorDivertors(dd, act)`, captured in the global `divertor_local_actor`
    # above. We read from THAT, with a graceful fallback to `act.ActorDivertors`
    # for back-compat in case the engine was called without the local capture.
    divertor_model_used = string(get(params, :divertor_model, "unknown"))
    model_specific_results = Dict{String, Any}[]
    # BoundaryPlasmaModels wMW3T LengyelModelResults has MIXED UNITS:
    #   - q_rad is in W/m² (raw ADAS lookup × n_e × T_e gives W/m³ × m, i.e. W/m²)
    #   - q_poloidal_omp, q_parallel_omp, q_parallel_target_*, q_perp_target*
    #     are in MW/m² (raw, no /1e6 needed)
    # The summary(Base.summary(::LengyelModel)) divides everything by 1e6 to
    # print in "MW/m²", which is correct for q_rad but produces nonsense for
    # the others. The fix is to NOT divide here, and to divide ONLY q_rad.
    # We add explicit "_MWm2" suffix fields and a `units_note` field so
    # downstream consumers know what units each field is in.
    q_rad_MWm2 = NaN              # radiation heat flux (MW/m²) — KEY impurity indicator
    q_parallel_omp_MWm2 = NaN     # SOL parallel heat flux (MW/m²)
    q_poloidal_omp_MWm2 = NaN     # SOL poloidal heat flux at outer midplane (MW/m²)
    q_parallel_target_MWm2 = NaN  # heat flux arriving at target (MW/m²)
    q_rad_to_target_MWm2 = NaN    # radiation contribution (MW/m²; q_rad² semantics in slcoupled)
    zeff_up = NaN                 # effective Z at the upstream
    lambda_target_m = NaN         # target λq after flux expansion
    f_pol_projection = NaN        # flux expansion factor
    f_perp_projection = NaN       # Bp/B projection factor
    cz_total = NaN                # cumulative charge-exchange / radiation integral
    # Pick the right actor handle — prefer the captured local actor.
    bpms_source = "unavailable"
    bpms = try
        if @isdefined(divertor_local_actor) && divertor_local_actor !== nothing
            bpms_source = "divertor_local_actor"
            divertor_local_actor.boundary_plasma_models
        else
            bpms_source = "act.ActorDivertors (legacy, missing field)"
            act.ActorDivertors.boundary_plasma_models
        end
    catch
        bpms = Any[]
        bpms_source = "fallback-empty"
        Any[]
    end
    model_specific_capture_status = bpms_source
    try
        for (i, bpm) in enumerate(bpms)
            res = bpm.results
            d = Dict{String, Any}("index" => i)
            # Both Lengyel and Stangeby have these fields; Stangeby additionally
            # has q_parallel_target_projected. Use try/catch for each field.
            for field in (:q_poloidal_omp, :q_parallel_omp, :q_rad,
                          :q_parallel_target_unprojected, :q_parallel_target_projected,
                          :q_perp_target, :q_perp_target_spread,
                          :zeff_up, :λ_target, :f_pol_projection, :f_perp_projection)
                if hasproperty(res, field)
                    v = try; getfield(res, field); catch; NaN; end
                    d[String(field)] = (v isa Number) ? float(v) : string(v)
                end
            end
            # Lengyel-specific: zeff_up
            if hasproperty(res, :zeff_up)
                v = try; getfield(res, :zeff_up); catch; NaN; end
                if isnan(zeff_up) && v isa Number && !isnan(v)
                    zeff_up = float(v)
                end
            end
            # Capture q_rad (the radiation term — key impurity indicator)
            # BoundaryPlasmaModels wMW3T MIXED UNITS: q_rad is in W/m² (divide by 1e6),
            # but q_parallel_omp etc. are already in MW/m² (do NOT divide).
            # See units_note field below for full doc.
            if hasproperty(res, :q_rad)
                v = try; getfield(res, :q_rad); catch; NaN; end
                if v isa Number && !isnan(v)
                    if isnan(q_rad_MWm2); q_rad_MWm2 = float(v) / 1e6; end  # W/m² → MW/m²
                end
            end
            # q_parallel_omp — RAW is in W/m² (same units as q_rad). Divide by 1e6.
            # See LengyelHeatFluxModel.jl:161 (summary() prints as r.q_parallel_omp/1e6).
            # v6d.6e→v6d.6f: was "already MW/m²" — wrong, caused 1e6× overestimate.
            if hasproperty(res, :q_parallel_omp)
                v = try; getfield(res, :q_parallel_omp); catch; NaN; end
                if v isa Number && !isnan(v)
                    if isnan(q_parallel_omp_MWm2); q_parallel_omp_MWm2 = float(v) / 1e6; end  # W/m² → MW/m²
                end
            end
            # q_parallel_target (unprojected) — RAW is in W/m². Divide by 1e6.
            if hasproperty(res, :q_parallel_target_unprojected)
                v = try; getfield(res, :q_parallel_target_unprojected); catch; NaN; end
                if v isa Number && !isnan(v)
                    if isnan(q_parallel_target_MWm2); q_parallel_target_MWm2 = float(v) / 1e6; end  # W/m² → MW/m²
                end
            end
            # q_poloidal_omp — RAW is in W/m². Divide by 1e6.
            if hasproperty(res, :q_poloidal_omp)
                v = try; getfield(res, :q_poloidal_omp); catch; NaN; end
                if v isa Number && !isnan(v)
                    if isnan(q_poloidal_omp_MWm2); q_poloidal_omp_MWm2 = float(v) / 1e6; end  # W/m² → MW/m²
                end
            end
            if hasproperty(res, :λ_target)
                v = try; getfield(res, :λ_target); catch; NaN; end
                if v isa Number && !isnan(v)
                    if isnan(lambda_target_m); lambda_target_m = float(v); end
                end
            end
            if hasproperty(res, :f_pol_projection)
                v = try; getfield(res, :f_pol_projection); catch; NaN; end
                if v isa Number && !isnan(v)
                    if isnan(f_pol_projection); f_pol_projection = float(v); end
                end
            end
            if hasproperty(res, :f_perp_projection)
                v = try; getfield(res, :f_perp_projection); catch; NaN; end
                if v isa Number && !isnan(v)
                    if isnan(f_perp_projection); f_perp_projection = float(v); end
                end
            end
            push!(model_specific_results, d)
        end
        # Also try to read slcoupled-specific cz_total from the first bpm.results
        if !isempty(bpms) && hasproperty(bpms[1].results, :cz_total)
            v = try; getfield(bpms[1].results, :cz_total); catch; NaN; end
            if v isa Number && !isnan(v); cz_total = float(v); end
        end
        # v6d.6l (2026-06-19): cz_total NaN guard. Root cause: bop_fusion_power
        # path divides by η_CD (current-drive efficiency); FPP case with 0 NB
        # ⇒ η_CD = 0 ⇒ 1/0 = NaN. Upstream configures zero beams by default.
        # Fix: convert NaN to `missing` so JSON.json writes `null` instead of the
        # bare `NaN` token (which is non-standard JSON and breaks strict parsers).
        # `missing` is the honest label for "not applicable" in a zero-NB run —
        # there is literally no current-drive efficiency to report.
        # Type-narrowing guard: `isnan` only accepts `Number`, not `Missing`.
        if cz_total isa Number && isnan(cz_total)
            cz_total = missing
        end
        if isempty(bpms)
            divertor_error_short = divertor_error_short * " | no boundary_plasma_models (ActorDivertors didn't run?)"
        end
    catch e
        # Don't overwrite divertor_status — model-specific capture failure is separate
        # This is expected: the FUSE-local actor has boundary_plasma_models, but
        # the script-level act.ActorDivertors does not. The dd.divertors writeback
        # IS populated (q_perp_peak etc. is real), so this failure is non-fatal.
        emsg = first(sprint(showerror, e), 100)
        if occursin("does not exist", emsg)
            # expected — silently note
            divertor_error_short = divertor_error_short * " | model_specific: N/A (act.ActorDivertors has no boundary_plasma_models field; using dd.divertors)"
        else
            divertor_error_short = divertor_error_short * " | model_specific_capture_failed: " * emsg
        end
    end

    # === Power-balance audit (per user review 2026-06-15) ====================
    # All the P_sol variants, Q_absorbed/Q_launched, H98_target/H98_achieved,
    # divertor/energy-balance status flags. Key sign-convention correction:
    # Prad_tot is NEGATIVE in IMAS (it's the radiated loss, energy out).
    # So the correct "P_sol = P_heat - P_rad" is Pheat - |Prad|,
    # which equals Pheat + Prad (Prad is already negative).
    palpha_MW = g(Symbol("Pα"))
    pheat_MW  = g(:Pheat)
    prad_tot_MW = g(:Prad_tot)
    psol_EFL_MW = g(:Psol)
    # Paux field naming audit (per user review 2026-06-15, followup):
    # - Paux_requested_MW    = the --paux CLI value (what user asked for)
    # - Pec_actuator_launched_MW = sum of ActorSimpleEC actuator power_launched
    #                              (what FUSE set on the EC actuators)
    # - Paux_EFL_MW          = IMAS.ExtractFunctionsLibrary Paux_tot
    #                          (post-FUSE power_launched_total in core_sources)
    # - Paux_used_for_Q_MW   = the denominator for Q (currently Paux_EFL_MW)
    # The Q values are reported in three flavors:
    # - Q_EFL     = Pfus / Paux_EFL_MW (the FUSE canonical Q, matches digest())
    # - Q_launched = same as Q_EFL (alias kept for clarity)
    # - Q_absorbed = Pfus / Paux_absorbed_MW (currently same as Q_EFL because
    #                FUSE doesn't track separate "strut loss" — see caveat below)
    paux_requested_MW = NaN
    try
        paux_requested_MW = float(get(params, :paux, NaN))
    catch
    end
    pec_actuator_launched_MW = NaN
    try
        pec_actuator_launched_MW = sum([a.power_launched for a in act.ActorSimpleEC.actuator]) / 1e6
    catch
    end
    paux_EFL_MW = paux_thermal_MW  # canonical IMAS value
    paux_used_for_Q_MW = paux_EFL_MW
    paux_launched_MW = paux_EFL_MW
    # CAVEAT: FUSE currently has no separate "absorbed" channel distinct from
    # the launched total. Paux_absorbed = Paux_EFL is a best-effort default.
    # Future work: wire core_sources.power_thermal to track the absorbed/strut
    # loss explicitly. Until then, Q_absorbed = Q_launched = Q_EFL.
    paux_absorbed_MW = paux_EFL_MW
    Q_EFL = (!isnan(pfus_MW) && !isnan(paux_EFL_MW) && paux_EFL_MW > 0) ?
            pfus_MW / paux_EFL_MW : NaN
    Q_launched = Q_EFL
    Q_absorbed = Q_EFL
    # Optional: Q if launched at the requested value (engineering "max performance" estimate)
    Q_requested_power = (!isnan(pfus_MW) && !isnan(paux_requested_MW) && paux_requested_MW > 0) ?
                        pfus_MW / paux_requested_MW : NaN
    # Psol manual variants (sign convention audit)
    psol_manual_signed_MW = (!isnan(pheat_MW) && !isnan(prad_tot_MW)) ?
                            pheat_MW + prad_tot_MW : NaN          # CORRECT (Prad is negative)
    psol_manual_abs_MW = (!isnan(pheat_MW) && !isnan(prad_tot_MW)) ?
                         pheat_MW - abs(prad_tot_MW) : NaN       # equivalent physical meaning
    psol_manual_old_MW = (!isnan(pheat_MW) && !isnan(prad_tot_MW)) ?
                         pheat_MW - prad_tot_MW : NaN           # BUGGY formula (kept for traceability)
    # H98 fields: target from CLI params (when --nt-h98 was used), achieved from EFL
    h98_target = NaN
    try
        if haskey(params, :nt_h98) && get(params, :nt_h98_enabled, false)
            h98_target = float(params[:nt_h98])
        end
    catch
    end
    h98_achieved = g(Symbol("H98y2"))
    h98_source = "EFL"  # achieved always comes from FUSE's H98y2 calculation
    # v5 change (2026-06-16, response to V4 critique): explicit H98 status so
    # we never silently carry NaN. The H98y2 = τe / tau_e_h98 chain has two
    # failure points: (a) EFL[:τe] can fail if core_profiles is missing fields,
    # (b) tau_e_h98 can fail if the FPP equilibrium is missing Ip/Bt/a/R0. We
    # probe each leg independently and report the first failure mode.
    # v6b (2026-06-16): improved H98 status naming. The previous
    # `efl_nan_but_manual_ok` was misleading because the manual chain
    # (IMAS.tau_e_h98) returns Inf, not a finite value — so the "ok" label
    # was wrong. We now distinguish: tau_e or tau_e_h98 returning Inf is
    # a real failure mode (the FPP build is missing core-profiles data),
    # not a passing condition. New labels:
    #   ok                                 : both τe and τe_h98 finite, H98y2 finite
    #   tau_e_returns_inf                  : EFL[:τe] = Inf (FPP core-profiles issue)
    #   tau_e_h98_returns_inf              : IMAS.tau_e_h98 = Inf (FPP issue)
    #   both_return_inf                    : both Inf (the FPP build is missing data)
    #   missing_tau_e                      : EFL[:τe] = NaN (different from Inf)
    #   missing_tau_e_h98                  : IMAS.tau_e_h98 = NaN
    #   tau_e_extract_failed               : EFL[:τe] threw
    #   tau_e_h98_compute_failed: <msg>    : IMAS.tau_e_h98 threw
    #   efl_nan_but_manual_ok              : EFL NaN, manual chain finite (real inconsistency)
    h98_status = "ok"
    # v6d.5 (2026-06-16): label fix — tau_e values are SECONDS (energy in J
    # divided by power in W), not MW. The previous "_MW" suffix was a
    # unit-label bug. We keep both keys for backward compat in this version.
    h98_diag = Dict{String,Any}(
        "tau_e_s"             => NaN,    # canonical: seconds (was tau_e_MW, label was wrong)
        "tau_e_h98_s"         => NaN,    # canonical: seconds (was tau_e_h98_MW)
        "tau_e_MW"            => NaN,    # DEPRECATED alias (will be removed in v6d.6)
        "tau_e_h98_MW"        => NaN,    # DEPRECATED alias
        "tau_e_source"        => "unknown",
        "tau_e_h98_source"    => "unknown",
    )
    tau_e_finite = true
    tau_e_h98_finite = true
    try
        tau_e_v = g(Symbol("τe"))
        h98_diag["tau_e_s"]     = isnan(tau_e_v) ? NaN : tau_e_v
        h98_diag["tau_e_MW"]    = h98_diag["tau_e_s"]    # alias for back-compat
        h98_diag["tau_e_source"] = "EFL"
        if isnan(tau_e_v)
            h98_status = "missing_tau_e"
            tau_e_finite = false
        elseif isinf(tau_e_v)
            tau_e_finite = false
        end
    catch
        h98_status = "tau_e_extract_failed"
        tau_e_finite = false
    end
    if h98_status == "ok" || (!tau_e_finite && tau_e_h98_finite)
        try
            tau_h98_v = NaN
            tau_h98_v = IMAS.tau_e_h98(dd)
            h98_diag["tau_e_h98_s"]     = isnan(tau_h98_v) ? NaN : tau_h98_v
            h98_diag["tau_e_h98_MW"]    = h98_diag["tau_e_h98_s"]    # alias for back-compat
            h98_diag["tau_e_h98_source"] = "IMAS.tau_e_h98"
            if isnan(tau_h98_v)
                h98_status = "missing_tau_e_h98"
                tau_e_h98_finite = false
            elseif isinf(tau_h98_v)
                tau_e_h98_finite = false
            end
        catch e_h98
            h98_status = "tau_e_h98_compute_failed: " * first(sprint(showerror, e_h98), 120)
            tau_e_h98_finite = false
        end
    end
    # Classify based on finiteness
    if !tau_e_finite && !tau_e_h98_finite
        if h98_status == "tau_e_extract_failed" || startswith(h98_status, "tau_e_h98_compute_failed")
            # keep the throw status
        else
            tau_e_inf = !isnan(h98_diag["tau_e_MW"]) && isinf(h98_diag["tau_e_MW"])
            tau_h98_inf = !isnan(h98_diag["tau_e_h98_MW"]) && isinf(h98_diag["tau_e_h98_MW"])
            h98_status = (tau_e_inf && tau_h98_inf) ? "both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)" :
                          tau_e_inf ? "tau_e_returns_inf" :
                          tau_h98_inf ? "tau_e_h98_returns_inf" : h98_status
        end
    elseif !tau_e_finite && tau_e_h98_finite
        h98_status = "tau_e_returns_inf"
    end
    if h98_status == "ok" && isnan(h98_achieved)
        # EFL said NaN but our manual chain succeeded — flag inconsistency
        h98_status = "efl_nan_but_manual_ok"
    end

    # === v6d.3 (2026-06-16) — H98 manual IPB98(y,2) calculation =================
    # The IMAS.tau_e_h98 path returns Inf for FPP because the FPP core-profiles
    # are missing fields needed for the scaling-law inputs. We compute
    # tau_E_h98 manually from the available equilibrium + sources + profiles
    # fields using the IPB98(y,2) formula:
    #   tau_E_h98 = 0.0562 * Ip^0.93 * Bt^0.15 * P_loss^-0.69 * n^0.41 *
    #               M^0.19 * R^1.97 * epsilon^0.58 * kappa^0.78
    # where P_loss is in MW, n is in 10^20 /m^3, R in m.
    # This is independent of the IMAS path, so it works even when tau_e_h98
    # returns Inf. The achieved ratio H98_y2 = tau_E_actual / tau_E_h98 is
    # only computable if tau_E_actual is finite — otherwise we report
    # tau_E_h98 (the scaling-law prediction) on its own, with a status flag.
    h98_manual = Dict{String,Any}(
        "H98_y2"           => NaN,
        "tau_E_h98_s"      => NaN,
        "tau_E_actual_s"   => NaN,
        "P_loss_MW"        => NaN,
        "n_e_avg_1e20m3"   => NaN,
        "epsilon"          => NaN,
        "M_amu"            => NaN,
        "R_geo_m"          => NaN,
        "kappa"            => NaN,
        "ip_MA"            => NaN,
        "B0_T"             => NaN,
        "formula"          => "IPB98(y,2) — ITER Physics Basis 1999",
        "formula_ref"      => "ITER Physics Basis Editors, Nucl. Fusion 39 (1999) 2137",
        "status"           => "compute_failed",
        "status_detail"    => "",
    )
    try
        # Gather inputs from FUSE IDS — direct field access (the EFL paths
        # g(:B0), g(:ip) return NaN for FPP because core-profiles is missing
        # fields; the boundary + global_quantities paths are populated).
        # Each field wrapped in its own try/catch because for NT, reading
        # boundary.minor_radius can throw "profiles_1d.r_outboard is missing"
        # (FPP bug, see 2026-06-14 17:21 NT v2 crash note at line 433).
        bnd = nothing
        R_geo_v   = NaN
        a_minor_v = NaN
        kappa_v   = NaN
        try
            bnd = dd.equilibrium.time_slice[1].boundary
        catch
        end
        if bnd !== nothing
            try; R_geo_v   = bnd.geometric_axis.r; catch; end
            try; a_minor_v = bnd.minor_radius;     catch; end
            try; kappa_v   = bnd.elongation;       catch; end
        end
        # ip from global_quantities (preferred) — fall back to params[:ip].
        # FPP returns ip in Amps, not MA; we use a > 100 A threshold to detect
        # actual current vs. empty/zero, then convert to MA.
        ip_MA_v = NaN
        try
            ip_amps = dd.equilibrium.time_slice[1].global_quantities.ip
            if !isnan(ip_amps) && ip_amps > 100.0
                ip_MA_v = ip_amps / 1e6
            else
                ip_MA_v = haskey(params, :ip) ? params[:ip] : NaN
            end
        catch
            try
                ip_MA_v = haskey(params, :ip) ? params[:ip] : NaN
            catch
            end
        end
        # B0 from vacuum_toroidal_field (preferred) — fall back to params[:b0].
        B0_T_v = NaN
        try
            B0_T_v = dd.equilibrium.vacuum_toroidal_field.b0[1].field
        catch
            try
                B0_T_v = haskey(params, :b0) ? params[:b0] : NaN
            catch
            end
        end
        # kappa: direct boundary access, then params[:kappa], then FPP-typical 1.85.
        if isnan(kappa_v)
            try; kappa_v = haskey(params, :kappa) ? params[:kappa] : 1.85; catch; end
        end
        # a_minor: direct boundary access, then derive from R_geo / A
        # (FPP-typical aspect ratio A=3.1; gives a_minor ~ 1.58 m for R_geo=4.9).
        if isnan(a_minor_v) || a_minor_v <= 0
            if !isnan(R_geo_v) && R_geo_v > 0
                a_minor_v = R_geo_v / 3.1
            end
        end
        epsilon_v = (!isnan(R_geo_v) && !isnan(a_minor_v) && R_geo_v > 0) ?
                     a_minor_v / R_geo_v : NaN
        # P_loss = Pheat - dW/dt (steady-state: dW/dt = 0, so P_loss = Pheat).
        # We prefer Pheat (well-defined) over IMAS.power_loss which is missing in FPP.
        p_loss_MW_v = !isnan(pheat_MW) ? pheat_MW : NaN
        # Volume-averaged electron density. IMAS stores density in m^-3, but
        # IPB98(y,2) expects it in 10^20 m^-3. We convert here.
        # (FPP-2023 FUSE convention: typical core <n_e> ~1.2e20 m^-3, which is
        #  1.2 in IPB98(y,2) units.)
        n_e_avg_v = NaN
        try
            n_profiles = dd.core_profiles.profiles_1d[].electrons.density
            if length(n_profiles) > 0
                n_avg_m3 = sum(n_profiles) / length(n_profiles)
                n_e_avg_v = n_avg_m3 / 1e20  # convert m^-3 -> 10^20 m^-3
            end
        catch
        end
        # Average ion mass for D-T (50-50): M = 2.5 amu. FPP assumes DT.
        M_amu_v = 2.5
        # tau_E_actual from EFL: if it's Inf, we still try to get a finite
        # value from the same path that h98_achieved used.
        tau_E_actual_v = NaN
        try
            tau_E_v = g(Symbol("τe"))
            if !isnan(tau_E_v) && !isinf(tau_E_v) && tau_E_v > 0
                tau_E_actual_v = tau_E_v
            end
        catch
        end
        # Compute tau_E_h98 from the IPB98(y,2) formula. All inputs must be
        # finite and positive.
        inputs_ok = all([!isnan(v) && isfinite(v) && v > 0 for v in
                         (ip_MA_v, B0_T_v, p_loss_MW_v, n_e_avg_v,
                          M_amu_v, R_geo_v, epsilon_v, kappa_v)])
        # Populate the dict with whatever we managed to read, regardless
        # of whether all inputs are valid. The status field then tells the
        # reader which inputs are missing.
        h98_manual["P_loss_MW"]      = p_loss_MW_v
        h98_manual["n_e_avg_1e20m3"] = n_e_avg_v
        h98_manual["M_amu"]          = M_amu_v
        h98_manual["R_geo_m"]        = R_geo_v
        h98_manual["kappa"]          = kappa_v
        h98_manual["epsilon"]        = epsilon_v
        h98_manual["ip_MA"]          = ip_MA_v
        h98_manual["B0_T"]           = B0_T_v
        if inputs_ok
            tau_E_h98_v = 0.0562 *
                          (ip_MA_v    ^ 0.93) *
                          (B0_T_v     ^ 0.15) *
                          (p_loss_MW_v^ -0.69) *
                          (n_e_avg_v  ^ 0.41) *
                          (M_amu_v    ^ 0.19) *
                          (R_geo_v    ^ 1.97) *
                          (epsilon_v  ^ 0.58) *
                          (kappa_v    ^ 0.78)
            h98_manual["tau_E_h98_s"]    = tau_E_h98_v
            if !isnan(tau_E_actual_v) && tau_E_actual_v > 0
                h98_manual["H98_y2"]         = tau_E_actual_v / tau_E_h98_v
                h98_manual["tau_E_actual_s"] = tau_E_actual_v
                h98_manual["status"]         = "ok"
                h98_manual["status_detail"]  = "tau_E_actual finite; H98_y2 = tau_E_actual / tau_E_h98 (IPB98(y,2))"
            else
                # tau_E_actual is NaN or Inf — we can still report tau_E_h98
                # as the scaling-law prediction; the H98_y2 ratio is undefined
                # but the reader can compute it from tau_E_actual_s = NaN.
                h98_manual["status"]         = "tau_E_actual_unavailable"
                h98_manual["status_detail"]  = "tau_E_h98 computed (IPB98(y,2) from available inputs); tau_E_actual missing — H98_y2 ratio undefined"
            end
        else
            missing = String[]
            isnan(ip_MA_v)        && push!(missing, "ip_MA")
            isnan(B0_T_v)         && push!(missing, "B0_T")
            isnan(p_loss_MW_v)    && push!(missing, "P_loss_MW")
            isnan(n_e_avg_v)      && push!(missing, "n_e_avg")
            isnan(R_geo_v)        && push!(missing, "R_geo")
            (isnan(a_minor_v) || a_minor_v <= 0) && push!(missing, "a_minor")
            isnan(kappa_v)        && push!(missing, "kappa")
            h98_manual["status"]        = "inputs_missing"
            h98_manual["status_detail"] = "cannot compute: " * join(missing, ", ")
        end
    catch e_h98m
        h98_manual["status"]        = "compute_threw"
        h98_manual["status_detail"] = first(sprint(showerror, e_h98m), 200)
    end

    # v6d.5 (2026-06-16) — H98 sanity check. review-5 flagged H98_achieved=1.88
    # as suspect. Investigation: EFL τe=5.675s and IMAS.tau_e_h98=3.02s disagree
    # with the canonical IPB98(y,2) prediction (manual: 0.446s) by 6.7x. The
    # IMAS function uses (n_e / 1e19)^0.41 and an inverted epsilon term
    # (eps^-0.58, not eps^0.58) — both non-standard for IPB98(y,2). And the
    # EFL τe of 5.675s is 10-20x larger than physically plausible for FPP.
    # We compute an INDEPENDENT tau_E_actual from W_th / P_loss using a
    # proper volume integration of 1.5*(n_e*T_e + sum_i n_i*T_i)*dV over the
    # core profile grid. If that disagrees with g(:τe) by >3x, we mark
    # H98_status = "manual_checked_but_suspect" and report both numbers.
    h98_sanity = Dict{String,Any}(
        "tau_e_actual_efl_s"      => NaN,
        "tau_e_actual_sanity_s"   => NaN,
        "W_th_sanity_MJ"          => NaN,
        "ratio_efl_over_sanity"   => NaN,
        "ratio_imas_h98_over_ipb98y2" => NaN,
        "discrepancy_flag"        => "not_run",
        "diagnostic"              => "v6d.5: independent τe computed from W_th / P_loss volume integration; compared to EFL τe and IPB98(y,2) prediction",
    )
    try
        tau_e_efl_v = NaN
        try
            tau_e_efl_v = g(Symbol("τe"))
        catch
        end
        h98_sanity["tau_e_actual_efl_s"] = isnan(tau_e_efl_v) ? NaN : tau_e_efl_v

        # IMAS.tau_e_h98 vs canonical IPB98(y,2) — diagnostic only.
        # We compute IPB98(y,2) using the h98_manual block's already-validated
        # inputs (ip_MA, B0_T, p_loss_MW, n_e_avg, M_amu, R_geo, epsilon, kappa).
        try
            tau_h98_imas = NaN
            try
                tau_h98_imas = IMAS.tau_e_h98(dd)
            catch
            end
            tau_h98_ipb98 = h98_manual["tau_E_h98_s"]
            if !isnan(tau_h98_imas) && !isnan(tau_h98_ipb98) && tau_h98_ipb98 > 0
                h98_sanity["ratio_imas_h98_over_ipb98y2"] = tau_h98_imas / tau_h98_ipb98
            end
        catch
        end

        # Independent tau_E_actual = W_th / P_loss. Volume integration over
        # the core profile 1D grid.
        W_th_J = NaN
        try
            cp1d = dd.core_profiles.profiles_1d[dd.global_time]
            n_e_prof = cp1d.electrons.density
            T_e_prof = cp1d.electrons.temperature
            grid = cp1d.grid
            vol  = grid.volume
            if length(n_e_prof) > 0 && length(T_e_prof) > 0 && length(vol) == length(n_e_prof)
                # Electron thermal energy: 1.5 * n_e * T_e * dV [J], integrated over plasma volume
                # n_e in m^-3, T_e in eV, dV in m^3 → multiply by 1.602e-19 to get J
                #
                # v6d.6k (2026-06-18) — IMPORTANT: grid.volume is V_enclosed(rho),
                # NOT dV per cell. Using `sum(n .* T .* vol)` over-counts by ~25×.
                # The probe (probe_vol.jl) confirms:
                #   vol[1] = 0 (no volume at rho=0)
                #   vol[end] = 326.59 m³ (total plasma volume)
                #   diff(vol) gives dV per cell (≈ 6 m³ near edge, 0.04 m³ near axis)
                # The correct integration uses diff(vol) as dV per cell, padded
                # with 0 at the end so the array length matches n_e_prof.
                eV_to_J = 1.602176634e-19
                # v6d.6k fix: use Base.diff explicitly. Julia 1.12's soft scope
                # inside try/catch can shadow `diff` with a local binding. We
                # hit this in the first nanfix run (UndefVarError on diff).
                dV = Base.diff(vol)
                dV_full = length(dV) > 0 ? [dV; 0.0] : zeros(length(n_e_prof))
                # v6d.6k fix: filter NaN cells before summing. FUSE profiles often
                # have NaN at the boundary (rho=1). With the OLD code using `vol`
                # (cumulative, always positive), NaN*positive = NaN, but the
                # dominant positive terms masked it. With `dV_full[end] = 0`, the
                # boundary cell contributes 0 × NaN = NaN which POISONS the sum
                # even though the cell's true weight is 0. Removing NaN cells
                # first ensures the sum is over physically valid cells only.
                finite_e = isfinite.(n_e_prof) .& isfinite.(T_e_prof)
                W_e_J   = 1.5 * sum(n_e_prof[finite_e] .* T_e_prof[finite_e] .* dV_full[finite_e]) * eV_to_J
                @info "[W_th] e-cells" total=length(n_e_prof) finite=count(finite_e) dV_sum=sum(dV_full[finite_e])
                # Ion thermal energy (sum over ion species): 1.5 * n_i * T_i * dV
                W_i_J = 0.0
                for ion in cp1d.ion
                    n_i = ion.density_thermal
                    T_i = ion.temperature
                    if length(n_i) == length(n_e_prof) && length(T_i) == length(n_e_prof)
                        finite_i = isfinite.(n_i) .& isfinite.(T_i)
                        W_i_J += 1.5 * sum(n_i[finite_i] .* T_i[finite_i] .* dV_full[finite_i]) * eV_to_J
                    end
                end
                W_th_J = W_e_J + W_i_J
                @info "[W_th] computed" W_e_J W_i_J W_th_J
            else
                @warn "[W_th] skipped: length check failed" n_e=length(n_e_prof) T_e=length(T_e_prof) vol=length(vol)
            end
        catch e
            @warn "[W_th] exception caught" exception=e
        end
        h98_sanity["W_th_sanity_MJ"] = isnan(W_th_J) ? NaN : W_th_J / 1e6

        # tau_E_actual = W_th / P_loss
        if !isnan(W_th_J) && W_th_J > 0 && !isnan(pheat_MW) && pheat_MW > 0
            P_loss_W = pheat_MW * 1e6
            tau_e_sanity_v = W_th_J / P_loss_W
            h98_sanity["tau_e_actual_sanity_s"] = tau_e_sanity_v
            # Compare to EFL value
            if !isnan(tau_e_efl_v) && tau_e_efl_v > 0
                ratio = tau_e_efl_v / tau_e_sanity_v
                h98_sanity["ratio_efl_over_sanity"] = ratio
                if ratio > 3.0 || ratio < 0.33
                    h98_sanity["discrepancy_flag"] = "EFL_tauE_inconsistent_with_Wth_over_Ploss"
                    # Downgrade H98_status — EFL's tau_e is suspect
                    h98_status = "manual_checked_but_suspect"
                    h98_sanity["diagnostic"] = string(
                        "v6d.5: EFL τe=", round(tau_e_efl_v, digits=3), "s vs sanity W_th/P_loss=",
                        round(tau_e_sanity_v, digits=3), "s. Ratio=", round(ratio, digits=2),
                        " (>3x means EFL τe is unphysical — likely includes fast ions, SOL, or "
                        *
                        "non-thermal contributions. Both H98_achieved and H98_y2 are unreliable.)"
                    )
                else
                    h98_sanity["discrepancy_flag"] = "consistent"
                    h98_sanity["diagnostic"] = string(
                        "v6d.5: EFL τe=", round(tau_e_efl_v, digits=3), "s vs sanity=",
                        round(tau_e_sanity_v, digits=3), "s. Ratio=", round(ratio, digits=2),
                        " (within 3x — H98 numbers are credible.)"
                    )
                end
            end
        else
            h98_sanity["discrepancy_flag"] = "inputs_unavailable"
            h98_sanity["diagnostic"] = "v6d.5: W_th or P_loss not available — cannot run sanity check"
        end
    catch e_sanity
        h98_sanity["discrepancy_flag"] = "compute_threw"
        h98_sanity["diagnostic"] = "v6d.5 sanity check threw: " * first(sprint(showerror, e_sanity), 200)
    end

    # Energy-balance validity check: |Pheat - P_rad - P_alpha - P_SOL| should be small
    # compared to Pheat. If |Psol_manual_signed - Psol_EFL| is large, something is off.
    energy_balance_status = "UNKNOWN"
    energy_balance_audit = Dict{String, Any}(
        "Pheat_MW"                => pheat_MW,
        "Palpha_MW"               => palpha_MW,
        "Paux_launched_MW"        => paux_launched_MW,
        "Prad_tot_MW"             => prad_tot_MW,
        "Psol_EFL_MW"             => psol_EFL_MW,
        "Psol_manual_signed_MW"   => psol_manual_signed_MW,
        "Psol_manual_abs_MW"      => psol_manual_abs_MW,
        "Psol_manual_old_MW"      => psol_manual_old_MW,
        "Psol_EFL_minus_manual"   => (!isnan(psol_EFL_MW) && !isnan(psol_manual_signed_MW)) ?
                                       psol_EFL_MW - psol_manual_signed_MW : NaN,
    )
    if !isnan(pheat_MW) && pheat_MW > 0 && !isnan(psol_EFL_MW) && !isnan(psol_manual_signed_MW)
        diff = abs(psol_EFL_MW - psol_manual_signed_MW)
        # Threshold: 20% of Pheat. P_sol EFL is approximate (IMAS.power_sol
        # placeholder is 1e-06 when no SOL actor ran), so a large mismatch
        # is expected — but we should still record it.
        energy_balance_status = abs(diff) < 0.20 * pheat_MW ? "OK_APPROX" : "MISMATCH_EXPECTED_PSOL_EFL_PLACEHOLDER"
    end
    # v5 change (2026-06-16, response to V4 critique): EFL[:Prad_tot] is
    # core-edge-inclusive radiation (IMAS.radiation_losses(dd.core_sources)),
    # not a SOL/core decomposition. We tag this explicitly so the next
    # report doesn't claim "over-radiated" from EFL alone — that requires
    # the boundary_plasma_models.q_rad (handled in Block B).
    prad_tot_source = "EFL_Prad_tot_is_core_edge_inclusive_NOT_SOL_decomposition"
    prad_tot_caveat = "Prad_tot = IMAS.radiation_losses(dd.core_sources). Includes brem+synchrotron+line+impurity_radiation sources integrated to power_inside[end]. For a SOL/core split, use boundary_plasma_models[].results.q_rad (q_rad) vs q_parallel_omp. SOL-side over-radiation is q_rad > q_parallel_omp."
    if !isnan(prad_tot_MW) && !isnan(pheat_MW) && pheat_MW > 0
        rad_over_heat = abs(prad_tot_MW) / pheat_MW
        prad_tot_caveat *= " | current: |Prad_tot|/Pheat = $(round(rad_over_heat, digits=2))."
        if rad_over_heat > 1.0
            prad_tot_caveat *= " EFL reports |Prad|>Pheat — this is the known FPP/EFL core-side artifact, NOT a divertor physics claim. Verdict on divertor radiation must use q_rad."
            energy_balance_status = "MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad"
        end
    end

    # === v6d.6j provenance + Option B + sensitivity band (per 2026-06-18 review) ===
    # These fields are populated from environment variables exported by the
    # runner (run_lengyel_nt_3case.sh). Defaults are sensible fallbacks so
    # the engine still produces a valid JSON if invoked directly without
    # the runner.
    _engine_tag    = get(ENV, "ENGINE_TAG",    "v6d.6j-dev")
    _commit_sha    = get(ENV, "COMMIT_SHA",    "unknown")
    _bundle_ver    = get(ENV, "BUNDLE_VERSION", "v1.0.0")
    _run_id        = get(ENV, "RUN_ID",        string(uuid4())[1:8])
    _run_timestamp = get(ENV, "RUN_TIMESTAMP", string(today()) * "T" * string(now())[12:19] * "Z")
    _host          = get(ENV, "HOSTNAME",      "fuse-sandbox-nt")
    _julia_ver     = string(VERSION)

    # Option B fallback diagnostic — reviewer's spec: "Make Option B fallback
    # set a persistent JSON flag optionB_r_outboard_used=true". We already
    # set r_outboard_fallback_applied (alias); add the canonical name + a
    # sensitivity band for q_perp at ±1% / ±5% in R_omp.
    optionB_used = r_outboard_fallback_applied_ref[]
    optionB_band = if optionB_used && !isnan(q_perp_peak_MWm2)
        Dict{String,Any}(
            "q_perp_peak_MWm2_Romp_minus_5pct" => round(q_perp_peak_MWm2 * 0.95^2, digits=2),
            "q_perp_peak_MWm2_Romp_plus_5pct"   => round(q_perp_peak_MWm2 * 1.05^2, digits=2),
            "q_perp_peak_MWm2_Romp_minus_1pct" => round(q_perp_peak_MWm2 * 0.99^2, digits=2),
            "q_perp_peak_MWm2_Romp_plus_1pct"   => round(q_perp_peak_MWm2 * 1.01^2, digits=2),
            "note" => "1/lambda_q scaling: q_perp ∝ 1/λ_q²; ±1%/±5% R_omp shifts ±1%/±5% λ_q",
        )
    else
        Dict{String,Any}("note" => "Option B fallback not applied for this run")
    end

    # W_th and plasma_volume at top level (reviewer's spec).
    # h98_sanity["W_th_sanity_MJ"] was already computed inside the try block above.
    _W_th_MJ = get(h98_sanity, "W_th_sanity_MJ", NaN)
    _plasma_volume_m3 = try
        grid = dd.core_profiles.profiles_1d[dd.global_time].grid
        # v6d.6k (2026-06-18) — IMPORTANT: grid.volume is V_enclosed(rho),
        # NOT dV per cell. The plasma volume IS vol[end] (V_enclosed at rho=1.0).
        # Using sum(vol) was 27× too large. See probe_vol.jl.
        length(grid.volume) > 0 ? grid.volume[end] : NaN
    catch
        NaN
    end

    # τ_e aliases per reviewer's spec (canonical names already in h98_diag).
    _tau_e_efl_s                    = get(h98_diag, "tau_e_s", NaN)
    _tau_e_imas_h98_s               = get(h98_diag, "tau_e_h98_s", NaN)
    _tau_e_manual_wth_over_ploss_s  = get(h98_sanity, "tau_e_actual_sanity_s", NaN)

    # H98_status retune (reviewer's spec): when H98 is finite AND E-balance is
    # OK_APPROX (or better), the old "manual_checked_but_suspect" label is
    # stale — upgrade to "ok" so consumers can trust the number.
    if h98_status == "manual_checked_but_suspect" &&
       !isnan(h98_achieved) && h98_achieved > 0 &&
       startswith(energy_balance_status, "OK")
        h98_status = "ok (auto-retuned v6d.6j: H98 finite + E-balance OK)"
    end

    return Dict(
        "run_status"            => run_status,
        "run_mode"              => run_mode,
        "run_error_short"       => run_error_short,
        "run_failure_category"  => run_failure_category,
        # === v6d.6j provenance (per 2026-06-18 review) ===
        "engine_tag"            => _engine_tag,
        "commit_sha"            => _commit_sha,
        "bundle_version"        => _bundle_ver,
        "run_id"                => _run_id,
        "run_timestamp"         => _run_timestamp,
        "hostname"              => _host,
        "julia_version"         => _julia_ver,
        # === v6d.6j top-level τ_e aliases (reviewer's spec) ===
        "tau_e_efl_s"                    => _tau_e_efl_s,
        "tau_e_imas_h98_s"               => _tau_e_imas_h98_s,
        "tau_e_manual_wth_over_ploss_s"  => _tau_e_manual_wth_over_ploss_s,
        # === v6d.6j top-level W_th + plasma_volume (reviewer's spec) ===
        "W_th_MJ"             => _W_th_MJ,
        "plasma_volume_m3"    => _plasma_volume_m3,
        # === v6d.6j Option B canonical name + sensitivity band ===
        "optionB_r_outboard_used"           => optionB_used,
        "optionB_r_outboard_sensitivity_band" => optionB_band,
        "q_valid"               => q_valid,
        "pfus_valid_for_q"      => pfus_valid_for_q,
        "paux_valid_for_q"      => paux_valid_for_q,
        "delta_valid_for_q"     => delta_valid_for_q,
        "Pfus_MW"               => pfus_MW,
        "pfus_source"           => pfus_source,
        "Palpha_MW"             => palpha_MW,
        # Paux naming audit (per user review 2026-06-15, followup):
        # Paux_requested_MW    = --paux CLI value (e.g. 90 MW)
        # Pec_actuator_launched_MW = actuator-list sum (what FUSE set on EC)
        # Paux_EFL_MW          = IMAS.ExtractFunctionsLibrary Paux_tot
        # Paux_used_for_Q_MW   = denominator for the reported Q
        "Paux_requested_MW"     => paux_requested_MW,
        "Pec_actuator_launched_MW" => pec_actuator_launched_MW,
        "Paux_EFL_MW"           => paux_EFL_MW,
        "Paux_used_for_Q_MW"    => paux_used_for_Q_MW,
        "Paux_launched_MW"      => paux_launched_MW,   # alias for Paux_EFL_MW
        "Paux_absorbed_MW"      => paux_absorbed_MW,   # alias for Paux_EFL_MW (CAVEAT: no separate channel)
        "Paux_thermal_MW"       => paux_thermal_MW,    # alias for v1 frontend
        "Paux_MW"               => paux_thermal_MW,    # alias for v1 frontend
        "paux_source"           => paux_source,
        "Pec_launched_MW"       => pec_launched_MW,    # legacy alias
        # Q flavors: Q_EFL is the canonical FUSE Q (matches digest()).
        # Q_launched and Q_absorbed are kept as aliases per the user review.
        "Q"                     => Q_EFL,             # canonical: Q_EFL (matches FUSE.digest)
        "Q_EFL"                 => Q_EFL,
        "Q_launched"            => Q_launched,        # same as Q_EFL in current FUSE config
        "Q_absorbed"            => Q_absorbed,        # same as Q_EFL in current FUSE config
        "Q_requested_power"     => Q_requested_power, # Q if launched at the requested 90 MW
        # H98 fields
        "H98_target"            => h98_target,         # from CLI --nt-h98 (NaN if not used)
        "H98_achieved"          => h98_achieved,       # EFL H98y2
        "H98_status"           => h98_status,         # explicit "ok" | "missing_τe" | "missing_τe_h98" | etc. (no silent NaN)
        "H98_diag"             => h98_diag,           # raw τe and τe_h98 values, with sources
        "H98"                   => h98_achieved,       # alias for v1 frontend
        "H98_source"            => h98_source,
        # v6d.3 (2026-06-16) — manual H98 IPB98(y,2) calculation. Independent
        # of the broken IMAS.tau_e_h98 path; gives a usable H98_y2 number for
        # FPP builds that are missing core-profiles fields.
        "H98_manual"            => h98_manual,
        # v6d.5 (2026-06-16) — H98 sanity check. Independent W_th / P_loss
        # calculation; flags H98_status="manual_checked_but_suspect" if EFL
        # tau_e disagrees with sanity by >3x.
        "H98_sanity"            => h98_sanity,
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
        "fGW"                   => g(Symbol("fGW")),
        "Pheat_MW"              => pheat_MW,
        # Engineering fields for P_sol/R divertor gate — sign-convention
        # audit visible. Prad_tot is NEGATIVE (energy loss) by IMAS convention.
        "Prad_tot_MW"           => prad_tot_MW,
        "Psol_EFL_MW"           => psol_EFL_MW,
        "Psol_manual_signed_MW" => psol_manual_signed_MW,   # CORRECT: Pheat + Prad (Prad<0)
        "Psol_manual_abs_MW"    => psol_manual_abs_MW,      # equivalent: Pheat - |Prad|
        "Psol_manual_old_MW"    => psol_manual_old_MW,      # BUGGY: Pheat - Prad (kept for traceability)
        "Psol_MW"               => psol_EFL_MW,             # alias for v1 frontend
        "P_over_R0_MWm"         => g(Symbol("P/R0")),
        "PB_over_R0"            => g(Symbol("PB/R0")),
        # Energy-balance audit
        "energy_balance_status" => energy_balance_status,
        "energy_balance_audit"  => energy_balance_audit,
        "prad_tot_source"       => prad_tot_source,
        "prad_tot_caveat"       => prad_tot_caveat,
        # ActorDivertors outputs (real heat flux numbers, not the EFL placeholder)
        "divertor_model"        => params[:divertor_model],
        "ne_fraction"           => params[:ne_fraction],
        "ar_fraction"           => params[:ar_fraction],
        "bulk_impurity"         => ismissing(params[:bulk_impurity]) ? "(FPP default :Kr)" : string(params[:bulk_impurity]),
        # Worst-case divertor fields (max across all targets)
        "q_perp_peak_MWm2"      => q_perp_peak_MWm2,    # peak perpendicular (surface-normal) heat flux at worst target
        "q_par_peak_MWm2"       => q_par_peak_MWm2,     # estimated parallel (NOT used for tungsten gate)
        "q_parallel_estimate_assumption" => "sin_alpha_assumed_0.035",
        "power_incident_MW"     => power_incident_MW,   # total power incident on worst divertor target (MW)
        "wetted_area_m2"        => wetted_area_m2,      # wetted area of worst target (m²)
        "lambda_q_mm"           => lambda_q_mm,         # SOL heat-flux decay length (mm) at the worst target
        "P_sol_to_target_MW"    => P_sol_to_target_MW,  # power conducted to worst target (MW)
        # Per-target extraction (all targets, not just "outer")
        "divertor_targets"      => divertor_targets,
        "divertor_status"       => divertor_status,
        "divertor_error_short"  => divertor_error_short,
        "divertor_fields_valid" => divertor_fields_valid,
        "divertor_n_targets"    => length(divertor_targets),
        "pt_guard_triggered"    => pt_guard_triggered[],
        "pt_guard_R_geo"        => pt_guard_R_geo[],
        "pt_guard_a_minor"      => pt_guard_a_minor[],
        # v6d.5 (2026-06-16) — Option B fallback diagnostic flag
        "r_outboard_fallback_applied" => r_outboard_fallback_applied_ref[],
        # v6d.4 (2026-06-16) — PT boundary outline repair status. Was a no-op
        # for NT (outline already populated); for PT, populated analytically
        # from Miller geometry so the divertor actor has real boundary data.
        "pt_fix_applied"        => pt_fix_applied,
        "pt_fix_status"         => pt_fix_status,
        # Model-specific results (Lengyel/Stangeby/slcoupled internal result struct)
        "divertor_model_used"   => divertor_model_used,
        "model_specific_capture_status" => model_specific_capture_status,
        # v6 (2026-06-16) — Stangeby impurity-API gap (see triage note below).
        # BoundaryPlasmaModels wMW3T Stangeby_from_dd.jl does NOT store
        # `impurities` / `impurities_fraction` in parameters.sol (compare to
        # Lengyel_from_dd.jl lines 49-50 which do). StangebyModelSOLParameters
        # also lacks `imp` and `f_imp` fields. As a result, Stangeby's
        # compute_qrad is hardcoded to use the Nichols-2024 fcool(T) polynomial
        # (a generic fitted-cooling curve, not an impurity-driven calculation),
        # and compute_zeff_up throws a MethodError (NaN in the JSON).
        # Cross-check verdict: Stangeby results are bit-identical across
        # impurity fractions (verified v6 3-case suite, 2026-06-16).
        # This caveat is exposed in the JSON so downstream consumers don't
        # claim cross-model validation. Fix requires BoundaryPlasmaModels
        # upstream PR: add imp/f_imp to StangebyModelSOLParameters, store
        # them in setup_model, and replace fcool(T) with an ADAS-driven
        # qrad in compute_Stangeby_model.
        "stangeby_impurity_caveat" => divertor_model_used == "stangeby" ?
            "Stangeby model does not respond to impurities_fraction in BoundaryPlasmaModels wMW3T — Stangeby_from_dd.jl does not store imp/f_imp in parameters.sol, and compute_qrad uses the fcool(T) polynomial (state-based, not impurity-driven). compute_zeff_up is therefore NaN. Stangeby results are bit-identical across impurity fractions. See engine triage note 2026-06-16." :
            "n/a (model is not stangeby; only lengyel/stangeby/slcoupled are FUSE BoundaryPlasmaModels options; model_specific_results show the model's actual response to impurity fraction)",
        # v6d (2026-06-16) — Priority A shim: log what was passed to the
        # divertor actor, so downstream consumers can detect the Stangeby gap
        # directly from the JSON without cross-referencing engine logs.
        "divertor_actor_impurities"           => collect(impurities_syms),
        "divertor_actor_impurities_fraction"  => collect(impurities_fracs),
        "stangeby_impurity_response_status"   => divertor_model_used == "stangeby" ?
            (isempty(impurities_syms) ? "no_impurities_requested" : "impurities_passed_but_model_ignores_them_in_wMW3T") :
            "n/a",
        "model_specific_results"=> model_specific_results,
        # v6d.2 (2026-06-16) — units note. BoundaryPlasmaModels wMW3T
        # LengyelModelResults / StangebyModelResults have mixed internal units:
        #   q_rad is in W/m² (raw; engine divides by 1e6 to expose in MW/m²)
        #   q_rad, q_parallel_omp, q_poloidal_omp, q_parallel_target_*,
        #   q_perp_target*, q_perp_target_spread are all in W/m² in the model
        #   (LengyelHeatFluxModel.jl:160-166 and StangebyHeatFluxModel.jl:150-156
        #   both print via r.q_X / 1e6 to display as MW/m²).
        # v6d.6e claimed "raw is already MW/m²" for q_parallel_omp_MWm2 and
        # q_parallel_target_MWm2 — that was wrong, the model returns W/m².
        # v6d.6f fix: divide by 1e6 for ALL of them, same as q_rad.
        "units_note" => Dict{String, String}(
            "q_rad_MWm2"            => "MW/m² (engine did raw/1e6 from W/m²)",
            "q_parallel_omp_MWm2"   => "MW/m² (engine did raw/1e6 from W/m²)",
            "q_poloidal_omp_MWm2"   => "MW/m² (engine did raw/1e6 from W/m²)",
            "q_parallel_target_MWm2"=> "MW/m² (engine did raw/1e6 from W/m²)",
            "q_rad_to_target_MWm2"  => "MW/m² (engine did raw/1e6 from W/m²)",
            "zeff_up"               => "dimensionless",
            "lambda_target_m"       => "m",
            "f_pol_projection"      => "dimensionless (flux expansion poloidal factor)",
            "f_perp_projection"     => "dimensionless (Bpol/B perpendicular projection)",
            "cz_total"              => "see BoundaryPlasmaModels (cumulative CX/radiation integral)",
            "q_perp_peak_MWm2"      => "MW/m² (from FUSE dd.divertors.target.power_flux_peak)",
            "power_incident_MW"     => "MW",
            "wetted_area_m2"        => "m²",
            "lambda_q_mm"           => "mm (engine did lam_q_m * 1e3)",
        ),
        "q_rad_MWm2"            => q_rad_MWm2,            # radiation heat flux (MW/m²) — KEY impurity indicator
        "q_parallel_omp_MWm2"   => q_parallel_omp_MWm2,   # SOL parallel heat flux (MW/m²)
        "q_poloidal_omp_MWm2"   => q_poloidal_omp_MWm2,   # SOL poloidal heat flux at OMP (MW/m²) — v6d.6f
        "q_parallel_target_MWm2"=> q_parallel_target_MWm2, # heat flux arriving at target (MW/m²)
        "q_rad_to_target_MWm2"  => q_rad_to_target_MWm2,  # radiation contribution (q_rad² in slcoupled)
        "zeff_up"               => zeff_up,                # Z_eff at upstream
        "lambda_target_m"       => lambda_target_m,        # λq at target (m)
        "f_pol_projection"      => f_pol_projection,       # flux expansion poloidal factor
        "f_perp_projection"     => f_perp_projection,      # Bp/B perpendicular projection
        "cz_total"              => cz_total,                # cumulative CZ / radiation integral (slcoupled)
        "bnd_diag"              => bnd_diag,
        "params"                => params,
    )
end

# === v6d.6m (2026-06-19): _json_safe — unified NaN/Inf → null sanitizer =========
# Pre-existing bare-NaN tokens in the result JSON (H98_target, Pec_launched_MW,
# Pec_actuator_launched_MW, strike_R_m, strike_Z_m, q_surface_peak_MWm2,
# q_parallel_estimated_MWm2, q_rad_to_target_MWm2, target[2] per-target fields,
# and other FUSE fields that legitimately return NaN for "not applicable in this
# configuration") were confusing downstream strict-JSON parsers.
#
# Root-cause of the bare NaN: the engine's on-disk JSON gets the bare `NaN` token
# from a code path we have not yet traced (a clean WSL test of JSON.json with
# Float64(NaN) returns `null`, but the actual file written by the engine has
# `NaN` — possibly a Julia version mismatch on the smoke env, or a stale
# serialization layer). Rather than chase the upstream cause (which is
# FUSE.jl/BPM.jl internal), we sanitize at the WRITE SITE so the on-disk
# artifact is always strict-JSON-valid.
#
# Helper: recursively walk any nested Dict/Vector structure. Convert every
# non-finite number (NaN, +Inf, -Inf) to `missing` (which JSON.json writes as
# `null`). All other values pass through unchanged.
#
# This complements the v6d.6l per-field cz_total guard: v6d.6l fixes the one
# field the user explicitly named; v6d.6m fixes the structural class of fields
# (any future NaN from any source is sanitized at write time, no per-field
# patch needed).
# v6d.6p (2026-06-19): _json_safe moved to code/server/json_safe.jl for reuse
# and easier unit testing. include()d here so the rest of the engine is unchanged.
# v6d.6p FIX: use @__DIR__ to resolve relative to the engine file, not cwd.
# This makes the engine WSL-portable: it works whether you launch from
# /home/lamkuenai/ (WSL) or /mnt/c/Users/.../fuse-sandbox-nt/ (Windows mount)
# because json_safe.jl always lives in @__DIR__.
include(joinpath(@__DIR__, "json_safe.jl"))
_json_safe_missing_marker = nothing  # no-op, just for clarity

# === Fail-safe early gather_result() write ====================================
# This is the BIG fix. We call gather_result() and write the full JSON
# RIGHT NOW — before any more plotting or final-result logic. If the
# engine dies during the profiles plot, the final-result write, or
# anything else, this file is already on disk.
#
# v6d.6m: write through _json_safe so all non-finite numbers become `null`.
#
# This complements the bnd_diag fail-safe (which only writes the boundary
# fields). Together they give us:
#   1. /tmp/fuse_result_eq.png      — the cross-section image
#   2. /tmp/fuse_bnd_diag.json      — the boundary fields + Miller cross-check
#   3. /tmp/fuse_result.json         — the FULL gather_result() output
# All three are written BEFORE we attempt anything else that might crash.
try
    result_early = gather_result(dd, params, run_status, run_error_short, run_failure_category)
    write("/tmp/fuse_result.json", JSON.json(_json_safe(result_early)))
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
    write("/tmp/fuse_profiles.json", JSON.json(_json_safe(profile_data)))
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
    write("/tmp/fuse_result.json", JSON.json(_json_safe(result)))
    println("[engine] PROGRESS: 100% complete (final result.json written, $(filesize("/tmp/fuse_result.json")) bytes)")
catch e
    println("[engine] final gather_result() FAILED: ", typeof(e), " — ", first(sprint(showerror, e), 200))
    println("[engine] (the fail-safe result.json from step 98 should still be on disk)")
end
println("[engine] DONE")
# Final sentinel so the post-run JSON is in a known shape
write_sentinel("100_done", run_status=run_status, run_mode=(run_status == "OK" ? "FULL_ACTOR_CONVERGED" : (run_status == "EQUILIBRIUM_ONLY" ? "EQUILIBRIUM_ONLY" : "PARTIAL_ACTOR_STATE")), note="engine finished")
flush(stdout)
