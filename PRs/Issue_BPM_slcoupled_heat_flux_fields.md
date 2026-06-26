# BPM.jl `slcoupled` does not write the standard divertor target heat-flux fields to either IMAS or BPM-internal paths

> **Severity**: HIGH — every FPP build with `slcoupled` divertor reports `q_perp_peak_MWm2 = null` (and the related `q_parallel_omp_MWm2`, `q_poloidal_omp_MWm2`, `q_parallel_target_MWm2` fields are also null) regardless of the BPM model that ran.
> **Affected component**: `BoundaryPlasmaModels.jl` `slcoupled` model (`src/slcoupled_from_dd.jl` and `src/slcoupled_model.jl`).
> **Status**: Engine-side mitigation **reverted** in v6d.6w (commit candidate). The honest state is: slcoupled heat-flux panel is genuinely not computable downstream of BPM wMW3T. Deferred to this upstream issue.
> **Pinned-repro engine commit**: TBD (currently v6d.6o-clirefactor, `b830761`).
> **Author**: Hermes agent, on behalf of FPP-NT project (bundle context: v1.3.0, v1.4.0).
> **Repro environment**: FPP-NT baseline (Ip=8MA, B0=5.5T, κ=1.85, δ=-0.1, ne=0, ar=0, Ne bulk impurity, fast_init=1).

## Summary

When FPP runs with the `slcoupled` divertor model (the FUSE.jl default that the FPP-NT project uses at B≥5.5T to avoid the `Lengyel` `FIELDS_MISSING` upstream gap), BoundaryPlasmaModels wMW3T populates `dd.core_sources`, `dd.equilibrium`, `dd.core_profiles` correctly — but the divertor target heat-flux fields that downstream consumers expect are **all null**:

| Field | Lengyel (working) | slcoupled (broken) |
|---|---|---|
| `dd.divertors.divertor[1].target[1].power_flux_peak.data[1]` (W/m²) | finite (e.g. 1.34e9) | null (no write) |
| `dd.divertors.divertor[1].target[1].power_incident.data[1]` (W) | finite (e.g. 25.5e6) | null (no write) |
| `dd.divertors.divertor[1].target[1].wetted_area.data[1]` (m²) | finite | null |
| `bpm.results.q_perp_target` (W/m²) | finite | finite but ~1000× too small for FPP-scale divertor |
| `bpm.results.q_perp_target_spread` (W/m²) | finite | 971,436 (interpreted as W/m² → 0.97 MW/m²; expected ~1000 MW/m²) |
| `bpm.results.q_parallel_omp` (W/m²) | finite | null (no write) |
| `bpm.results.q_poloidal_omp` (W/m²) | finite | null (no write) |
| `bpm.results.q_parallel_target_unprojected` (W/m²) | finite | null (no write) |
| `bpm.results.q_parallel_target_projected` (W/m²) | finite | null (no write) |
| `bpm.results.q_rad` (W/m²) | finite | finite (4300 MW/m² at FPP-NT B=5.5T — this is the **only** slcoupled-populated heat-flux-like field) |
| `bpm.results.λ_target` (m) | finite | finite (~0.66 mm) |
| `bpm.results.f_pol_projection` | finite | finite (0.0357) |
| `bpm.results.zeff_up` | finite | null |
| `bpm.results.cz_total` | finite | finite (0.0) |

This makes the slcoupled divertor unusable for any downstream analysis that needs the target heat-load (tungsten limit check, divertor geometry sizing, etc.). The FPP-NT project's v1.3.0 Q-Threshold Sweep (engine v6d.6u, 9 bit-identical runs at B=5.5T, Paux∈[30,200] MW) and v1.4.0 design matrix (planned, 9-run Ip × B sweep) both have a `q_perp_peak_MWm2 = null` column in their CSVs for this reason.

The only `slcoupled` field that **does** carry heat-flux information is `q_rad_MWm2` (radiation), which is a core/SOL radiation flux, not a target load. It's not a substitute for `q_perp_peak`.

## Repro

### Setup
```bash
git clone https://github.com/ProjectTorreyPines/FUSE.jl.git
cd FUSE.jl
# Use the engine commit pinned in v6d.6o (b830761) or HEAD of master
git checkout b830761
# Activate the same Julia env the FPP-NT project uses
julia --project=/path/to/v1.12-env
```

### Minimal repro (FPP-NT, slcoupled)
```julia
using FUSE, IMAS, BoundaryPlasmaModels

# Build the FPP case (NT inverted-D, default FPP parameters, slcoupled)
ini, act = FUSE.case_parameters(:FPP);
ini.equilibrium.ip = 8.0e6;        # 8 MA
ini.equilibrium.B0  = 5.5;         # 5.5 T (the v1.3.0 sweet spot)
ini.equilibrium.κ   = 1.85;
ini.equilibrium.δ   = -0.1;        # inverted-D
ini.core_profiles.ne_setting = :ne_line;
ini.pedestal.neped = 1.0e20;
ini.impurity.impurity_species = ["Ne"];
ini.thermal_neutrals.Δf = 0.5;
ini.divertors.divertor_model = :slcoupled;   # <-- the broken case

# Init + run all actors
dd = FUSE.init(ini, act);
FUSE.ActorStationaryPlasma(dd, act; max_iterations=5);

# Inspect the divertor target fields
println("--- IMAS dd.divertors.target (expected: finite W/m²) ---")
for tgt in dd.divertors.divertor[1].target
    println("  target $(tgt.index): power_flux_peak = $(tgt.power_flux_peak.data[1] |> x -> isnan(x) ? "NaN/null" : x)")
end

# Inspect the BPM internal results
println("--- BPM bpm.results (expected: finite MW/m²) ---")
bpm = act.ActorDivertors.boundary_plasma_models[1]
res = bpm.results
for fname in [:q_perp_target, :q_perp_target_spread, :q_parallel_omp,
              :q_poloidal_omp, :q_parallel_target_unprojected, :q_rad]
    v = hasproperty(res, fname) ? getfield(res, fname) : "<missing>"
    println("  $fname = $v")
end
```

### Expected output (v6d.6o-clirefactor engine, FPP slcoupled)

```
--- IMAS dd.divertors.target (expected: finite W/m²) ---
  target 1: power_flux_peak = NaN/null
--- BPM bpm.results (expected: finite MW/m²) ---
  q_perp_target = 48571.79
  q_perp_target_spread = 971435.75
  q_parallel_omp = <missing>
  q_poloidal_omp = <missing>
  q_parallel_target_unprojected = <missing>
  q_rad = 4.300e9
```

The `q_perp_target_spread = 971,435.75` value, if interpreted as W/m², gives 0.97 MW/m² — **3 orders of magnitude below the expected ~1000 MW/m²** for an FPP-class divertor (Eich 2013 scaling at P_sol=80 MW, B=5.5T, R_omp=4.9m gives ~1200 MW/m²). The matching v1.1.0 lengyel run on the same machine gave `q_perp_peak_MWm2 = 1341.89`. The slcoupled field is either in a non-physical unit convention or BPM.jl's `slcoupled` does not produce a physical target heat flux at all in this configuration.

## What we tried (mitigations that didn't work)

1. **v6d.6w engine-side fallback** (commit candidate, **REVERTED**): read `bpm.results.q_perp_target_spread / 1e6` when IMAS `dd.divertors.target.power_flux_peak` was empty. Smoke test produced `q_perp_peak_MWm2 = 0.97` — 1000× too small. Reverted because publishing this value as a heat-load metric would be misleading.
2. **Derived `q_perp = q_parallel_omp × sin(α)`**: not possible because `q_parallel_omp` is also null for slcoupled.
3. **Switch back to Lengyel**: works at B≤5.0T but fails at B≥5.5T with `FIELDS_MISSING` (separate BPM.jl upstream gap, see PR_FPP_PT_boundary_outline). The FPP-NT v1.2.0 B-sweep confirmed this: B=5.5T and above all return `divertor_status=FIELDS_MISSING` for lengyel.

## Suggested upstream fix

The `slcoupled` model in `BoundaryPlasmaModels/src/slcoupled_model.jl` (or its `_from_dd.jl` driver) needs to:
1. Compute the perpendicular target heat flux consistently with the lengyel/stangeby models, using P_sol, the Eich 2013 λq scaling, and the target incidence angle α.
2. Write to all the standard IMAS `dd.divertors.target[*].power_flux_peak.data[1]` (W/m²), `power_incident.data[1]` (W), `wetted_area.data[1]` (m²), and `two_point_model[].sol_heat_decay_length` paths.
3. Also populate `bpm.results.q_perp_target` and `bpm.results.q_perp_target_spread` in the same MW/m² convention as lengyel/stangeby so downstream consumers don't have to do unit translation.
4. Populate `bpm.results.q_parallel_omp`, `q_poloidal_omp`, `q_parallel_target_*` for symmetry with the other models.

A reference implementation in lengyel is in `BoundaryPlasmaModels/src/lengyel_from_dd.jl:90-150` (Lengyel + Stangeby both share the same `setup_model` infrastructure; slcoupled was added later and may have skipped the field-emission step).

## Context: FPP-NT project

- **v1.3.0 Q-Threshold Sweep** (FPP-NT B=5.5T, 9 Paux values, slcoupled, 2026-06-19): Q=5.36 is the structural max at FPP-NT B=5.5T. Result: `outputs/v1.3.0_20260619/q_threshold_sweep.csv` — `q_perp_peak_MWm2` column is empty for all 9 runs.
- **v1.4.0 Design Matrix** (planned, 9-run Ip × B sweep, slcoupled, 2026-06-26): same gap will appear in the heat-load panel of the 4 heatmaps.
- **FPP-NT v1.2.0 B-Sweep** (lengyel, 7 B values, 2026-06-19): `q_perp_peak_MWm2` populated at B≤5.0T (1342, 1016 MW/m²) and null at B≥5.5T (`FIELDS_MISSING`).

When this issue is fixed, the FPP-NT project's v1.3.0 and v1.4.0 heat-load panels become retroactively populated by a single re-run of the 9 (or 18) sweeps.

## Test surface (would close this issue)

A regression test that asserts for FPP slcoupled:
- `dd.divertors.divertor[1].target[1].power_flux_peak.data[1]` is finite, > 0, < 1e4 (MW/m² tungsten limit)
- `bpm.results.q_perp_target` is finite, in range [100, 5000] MW/m²
- `bpm.results.q_perp_target_spread >= bpm.results.q_perp_target` (spread > peak)
- `bpm.results.q_parallel_omp` is finite, > 0
- The IMAS `power_flux_peak.data[1] / 1e6` agrees with `bpm.results.q_perp_target` within 5%

The FPP-NT project can host the integration test; upstream BPM.jl would just need the field-emission fix.

## Contact

Filed by the FPP-NT project (Hermes agent, K Lam). Happy to provide the pinned-repro commit, the full smoke JSON, or run additional diagnostics on a candidate fix.
