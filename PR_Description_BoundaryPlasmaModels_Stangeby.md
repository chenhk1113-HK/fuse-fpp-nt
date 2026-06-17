# Upstream PR: BoundaryPlasmaModels — Stangeby impurity-API gap

**Repo:** https://github.com/ProjectTorreyPines/BoundaryPlasmaModels.jl (or canonical fork — check the FPP build manifest)

**Title:** Store `impurities` / `impurities_fraction` in `StangebyModelSOLParameters`; replace `fcool(T)` with ADAS-driven `qrad`

**Branch name:** `stangeby-impurity-api`

**Labels:** `bug`, `enhancement`, `divertor`, `stangeby`

---

## Problem

`Stangeby_from_dd.jl::setup_model` accepts `impurities` and `impurities_fraction` as kwargs (lines 19-22) but **never stores them in `boundary_plasma_model.parameters.sol`**. `StangebyModelSOLParameters` struct lacks `imp` and `f_imp` fields (compare to `LengyelModelSOLParameters` which has both).

As a result:

- `Stangeby.compute_qrad` (in `StangebyHeatFluxModel.jl` line 108) is hardcoded to use the Nichols-2024 `fcool(T)` polynomial — a generic fitted-cooling curve, not impurity-driven. So `qrad` does not change with `f_imp`.
- `Stangeby.compute_zeff_up` (in `StangebyHeatFluxModel.jl` line 114) requires `par.sol.imp` to look up the ADAS `Zeff` function. With `imp` missing, it throws a `MethodError`, which FUSE swallows and reports as `zeff_up = NaN`.

**Symptom (verified in FPP NT 3-case suite, 2026-06-16):** Stangeby results are bit-identical across all three impurity fractions (ne=0%, Ne 2%, Ar 0.5%):

| Field | ne=0% | Ne 2% | Ar 0.5% |
|---|---|---|---|
| `q_rad` (W/m²) | 11.6 | 11.6 | 11.6 |
| `q_parallel_omp` (MW/m²) | 32.4 | 32.4 | 32.4 |
| `zeff_up` | NaN | NaN | NaN |

The Lengyel model (same BoundaryPlasmaModels package) does respond correctly to `f_imp`: at Ne 2%, `q_rad = 45 MW/m²` and `zeff_up = 2.1`.

---

## Proposed fix (1-4 hours, depending on ADAS integration depth)

### 1. Add typed fields to `StangebyModelSOLParameters`

In the types file (next to `StangebyModelSOLParameters` definition), mirror `LengyelModelSOLParameters`:

```julia
struct StangebyModelSOLParameters{T<:Number} <: BoundaryPlasmaModelParameters
    # ... existing fields ...
    imp :: Entry{Vector{Symbol}}                # NEW
    f_imp :: Entry{Vector{Float64}}             # NEW
end
```

### 2. Store impurities in `setup_model`

In `Stangeby_from_dd.jl`, mirror `Lengyel_from_dd.jl` lines 49-50. Inside `setup_model` after `boundary_plasma_model.parameters.sol` is created:

```julia
if haskey(boundary_plasma_model.parameters, :sol)
    boundary_plasma_model.parameters.sol[:imp]   = impurities_syms
    boundary_plasma_model.parameters.sol[:f_imp] = impurities_fracs
else
    boundary_plasma_model.parameters.sol = Dict(:imp => impurities_syms, :f_imp => impurities_fracs)
end
```

### 3. Add a `compute_zeff_up` that uses `imp` / `f_imp`

```julia
function compute_zeff_up(par::StangebyModelParameters)
    if hasproperty(par.sol, :imp) && hasproperty(par.sol, :f_imp) &&
       !isempty(par.sol.imp) && !isempty(par.sol.f_imp)
        zeff = ADAS.get_Zeff(par.sol.imp)
        return zeff(par.sol.f_imp, par.sol.n_up, par.sol.T_up)
    else
        # Backwards-compat fallback: no impurities → pure D-T → zeff = 1.0
        return 1.0
    end
end
```

### 4. Replace `fcool(T)` with ADAS-driven `qrad` (preferred, optional but recommended)

The current `compute_qrad(par, r)` uses `fcool(r.T_target)` (Nichols-2024 polynomial). Replace with an ADAS-driven version similar to Lengyel:

```julia
function compute_qrad(par::StangebyModelParameters, r::StangebyModelResults)
    if hasproperty(par.sol, :imp) && hasproperty(par.sol, :f_imp) &&
       !isempty(par.sol.imp)
        # ADAS path: analogous to Lengyel's V_lengyel_ADAS
        return par.sol.f_adhoc * par.sol.n_up * par.sol.T_up * V_stangeby_ADAS(par.sol, par.integral)
    else
        # Backwards-compat fallback: fcool(T) for unseeded case
        return (1 - fcool(r.T_target)) * r.q_parallel_omp
    end
end
```

If a full ADAS implementation is too long for this PR, at minimum add the `compute_zeff_up` path so the field is no longer NaN, and accept that `qrad` will continue to be state-based. The next PR can do the full ADAS path.

### 5. Unit test

Add a test in `test/` (or wherever BoundaryPlasmaModels tests live):

```julia
@testset "Stangeby impurity response" begin
    par = StangebyModelParameters(...)  # set up a test case with Ne 2% + Ar 0.5%
    r = run(par)
    @test r.q_rad > 0  # should be > 0 with Ne seeded
    @test isfinite(r.zeff_up)  # should not be NaN
    @test r.zeff_up > 1.0  # Ne/Ar impurities raise Zeff above 1.0
end
```

---

## Verification (FUSE side, after PR merged)

Re-run the FPP NT 3-case Stangeby suite (ne=0%, Ne 2%, Ar 0.5% at delta=-0.1). Expected:

- `q_rad` varies with `f_imp` (Ne 2% → ~40-50 MW/m², Ar 0.5% → ~30-40 MW/m², unseeded → 0 or very small).
- `zeff_up` is finite and > 1.0 for seeded cases (~2.0-2.1).
- `stangeby_impurity_response_status` (a JSON field in the FUSE engine shim) should switch to `"n/a"` once the upstream fix lands.

The FUSE engine shim can then be removed (the field-level detection of the gap is no longer needed).

---

## Effort estimate

- Adding typed fields + storing in setup_model: 30 min.
- Adding `compute_zeff_up` ADAS path: 30-60 min.
- Replacing `fcool(T)` with full ADAS qrad: 1-2 hours.
- Tests + verification: 1-2 hours.
- **Total: 1-4 hours** (matches the estimate in `consider-1.docx`).
