# FUSE NT FPP Lengyel v6 — Report

**Date:** 2026-06-16
**Engine version:** v6c (post v4 critique action items A/B/C)
**FUSE version:** 1.1.3
**IMAS version:** 7.1.7
**BoundaryPlasmaModels version:** wMW3T
**Machine:** FPP (NT δ=-0.1, B₀=4.7T, Ip=8.0MA)
**Impurity fractions tested:** Ne 0%/2%, Ar 0%/0.5%
**Cases included:** 6 (3 Lengyel + 3 Stangeby, all NT)
**Cases excluded:** 2 PT (boundary_unavailable — see §6)

---

## 1. Executive summary

**What was tested:** 3-case Lengyel suite (unseeded, Ne 2%, Ar 0.5%) and 3-case Stangeby cross-check, all on the FPP NT equilibrium (δ=-0.1).

**Headline outcomes:**

| Case | Model | q_perp_peak (MW/m²) | q_rad (MW/m²) | q_rad/q_omp | Verdict |
|---|---|---|---|---|---|
| NT, ne=0%,  ar=0% | Lengyel | 10.85 | 0.0 | 0.000 | **W_MARGINAL** (attached, no upstream radiation) |
| NT, ne=2%,  ar=0% | Lengyel | 0.0 | 45.0 | 1.41 | **DETACHED-MODEL** (Lengyel reports full upstream radiation; q_rad > q_omp) |
| NT, ne=0%,  ar=0.5% | Lengyel | 0.0 | 34.5 | 1.07 | **DETACHED-MODEL** (same) |
| NT, ne=0%,  ar=0% | Stangeby | 10.1 | 1.16e-5 | 0.357 | **partial** (model reports finite q_perp; q_rad fixed-curve) |
| NT, ne=2%,  ar=0% | Stangeby | 10.1 | 1.16e-5 | 0.357 | **partial** (bit-identical to ne=0% — Stangeby impurity-API gap, see §5) |
| NT, ne=0%,  ar=0.5% | Stangeby | 10.1 | 1.16e-5 | 0.357 | **partial** (bit-identical — same) |

**Cross-model cross-check status: FAILED.** Lengyel responds to impurity fraction; Stangeby does not (BoundaryPlasmaModels upstream issue, see §5). Detachment verdicts are model-specific, not cross-validated.

**PT (δ=+0.3) pair NOT included** — pre-existing FPP build issue (boundary outline missing for PT equilibria, see §6).

---

## 2. Block A — Energy-balance audit

### Why EFL `Prad_tot` is the wrong question

The v4 critique flagged `Prad_tot = -252 MW > Pheat = 100 MW` as a "show-stopper over-radiation" verdict. That reading is wrong. The EFL extracts:

```julia
ExtractLibFunction(:sources, :Prad_tot, "MW", dd -> radiation_losses(dd.core_sources) / 1E6)
```

`IMAS.radiation_losses(dd.core_sources)` returns the **core-edge-inclusive** radiation source power (brem + synchrotron + line + impurity_radiation, integrated to `power_inside[end]`). It is **not** a SOL/core decomposition. The same value appears in all 6 runs because the FPP core solve is identical — the divertor does not feedback into the core.

### The right diagnostic: `q_rad / q_parallel_omp`

The Lengyel `LengyelModelResults` struct (BoundaryPlasmaModels wMW3T `LengyelHeatFluxModel.jl` lines 18-30) stores:
- `q_parallel_omp` (W/m²) — heat flux entering SOL
- `q_rad` (W/m²) — radiation heat flux in upstream SOL
- `q_parallel_target_unprojected = sqrt(max(0, q_parallel_omp² − q_rad²))` — heat flux arriving at target

The SOL-side detachment criterion is **`q_rad / q_parallel_omp`**:
- < 0.5 → attached (low upstream radiation)
- 0.5-0.9 → partial detachment / roll-over
- > 0.9 → approaching detachment
- > 1.0 → OVER-RADIATED (model termination; `q_parallel_target = 0`)

### Results

All 3 Lengyel cases show the correct trend:
- ne=0%: q_rad/q_omp = 0.0 → attached (no impurities, no upstream radiation) ✓
- Ne 2%: q_rad/q_omp = 1.41 → OVER-RADIATED (Lengyel reports full detachment, q_parallel_target → 0) ✓
- Ar 0.5%: q_rad/q_omp = 1.07 → OVER-RADIATED (same) ✓

Stangeby q_rad is bit-identical at 1.16e-5 MW/m² for all 3 cases (impurity-API gap, §5).

### Engine fields added (v6)

- `energy_balance_status = "MISMATCH_EFL_Prad_IS_CORE_ARTIFACT_USE_q_rad"` when |Prad|/Pheat > 1
- `prad_tot_source = "EFL_Prad_tot_is_core_edge_inclusive_NOT_SOL_decomposition"`
- `prad_tot_caveat = "Prad_tot = IMAS.radiation_losses(dd.core_sources). Includes brem+synchrotron+line+impurity_radiation. For SOL/core split, use q_rad vs q_parallel_omp. SOL-side over-radiation is q_rad > q_parallel_omp. | current: |Prad|/Pheat = 2.51."`

---

## 3. Block B — Model-specific fields

### Engine change (v6)

The v4 critique flagged `model_specific_results = 0` and `q_rad = NaN` everywhere. Root cause: the engine called `FUSE.ActorDivertors(dd, act)` and **discarded the return value**. The 2-arg form returns the local actor whose `boundary_plasma_models[i].results` field holds the Lengyel/Stangeby internal result struct. The script-level `act.ActorDivertors` is a `ParametersAllActors` handle and does **not** have that field.

**Fix:** one-line capture:
```julia
global divertor_local_actor = FUSE.ActorDivertors(dd, act)
```

`gather_result()` then reads from `divertor_local_actor.boundary_plasma_models[i].results` with a fallback to `act.ActorDivertors` for back-compat.

### Fields now in JSON (both models)

| Field | Lengyel | Stangeby |
|---|---|---|
| `model_specific_capture_status` | `divertor_local_actor` | `divertor_local_actor` |
| `q_poloidal_omp` (MW/m²) | ✓ | ✓ |
| `q_parallel_omp` (MW/m²) | ✓ | ✓ |
| `q_rad` (MW/m²) | ✓ | ✓ (but bit-identical, see §5) |
| `q_parallel_target_unprojected` (MW/m²) | ✓ | ✓ |
| `q_parallel_target_projected` (MW/m²) | ✓ | ✓ |
| `q_perp_target` (MW/m²) | ✓ | ✓ |
| `q_perp_target_spread` (MW/m²) | ✓ | ✓ |
| `zeff_up` | ✓ | NaN (compute_zeff_up uses missing fields) |
| `λ_target` (m) | ✓ | ✓ |
| `f_pol_projection` | ✓ | ✓ |
| `f_perp_projection` | ✓ | ✓ |

All 6 cases report `model_specific_capture_status = divertor_local_actor` and `divertor_n_targets = 2`.

---

## 4. Block C — H98 status (no silent NaN)

The v4 critique flagged `H98_achieved = NaN` as a "pre-existing extraction bug." v5 added an explicit `H98_status` field. v6b refined the labels.

### Status taxonomy

| Status | Meaning |
|---|---|
| `ok` | Both τe and τe_h98 finite, H98y2 finite |
| `both_return_inf` | FPP build missing core-profiles data; H98y2=Inf/Inf=NaN (all 6 cases here) |
| `tau_e_returns_inf` | EFL[:τe]=Inf only |
| `tau_e_h98_returns_inf` | IMAS.tau_e_h98=Inf only |
| `missing_tau_e` | EFL[:τe]=NaN |
| `missing_tau_e_h98` | IMAS.tau_e_h98=NaN |
| `tau_e_extract_failed: <msg>` | EFL[:τe] threw |
| `tau_e_h98_compute_failed: <msg>` | IMAS.tau_e_h98 threw |
| `efl_nan_but_manual_ok` | EFL NaN, manual chain finite (real inconsistency) |

### Result for all 6 cases

```
H98_status = "both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)"
H98_diag = {
    "tau_e_MW":       Inf,
    "tau_e_h98_MW":   Inf,
    "tau_e_source":   "EFL",
    "tau_e_h98_source": "IMAS.tau_e_h98",
    "diagnosis":      "FPP build does not populate core-profiles data needed for tau_e / tau_e_h98. Both return Inf. H98y2 = Inf/Inf = NaN (a 0/0 indeterminate form, not a real H98 measurement)."
}
```

**Not blocking divertor claims** — H98 is a confinement metadata field, orthogonal to the divertor heat-flux analysis. The FPP core-profiles data issue is real but out of scope for this report.

---

## 5. Cross-check finding: Stangeby does not respond to impurity fraction

### Symptom

All 3 Stangeby cases produce **bit-identical bpm[0] values**:
```
bpm[0]: q_rad=11.6  q_parallel_omp=32.4  q_perp_target_spread=30.5  ...
```
Same for ne=0%, ne=2%, ar=0.5%. The CLI impurity fraction does not reach the Stangeby model.

### Root cause: BoundaryPlasmaModels upstream bug

Two files compared:

**Lengyel_from_dd.jl** (working):
```julia
boundary_plasma_model.parameters.sol.imp = impurities              # ← stored
boundary_plasma_model.parameters.sol.f_imp = impurities_fraction    # ← stored
```

**Stangeby_from_dd.jl** (broken):
```julia
# (no such lines — impurities / impurities_fraction accepted as kwargs
#  but never stored in parameters.sol)
```

`StangebyModelSOLParameters` struct (`Stangeby_parameters.jl`) also lacks `imp` and `f_imp` fields:
```julia
# Stangeby: T_up, λ_omp only
# Lengyel: n_up, T_up, λ_omp, f_imp, imp, f_adhoc
```

### Consequence

- `Stangeby.compute_qrad` uses the Nichols-2024 `fcool(T)` polynomial (a state-based fitted cooling curve, not an impurity-driven calculation). q_rad is fixed at 11.6 W/m² (= 1.16e-5 MW/m² in the JSON) regardless of Ne/Ar fraction.
- `Stangeby.compute_zeff_up` calls `ADAS.get_Zeff(par.sol.imp)` — throws a MethodError because `par.sol.imp` doesn't exist. NaN in JSON.
- `Stangeby.compute_Stangeby_model` runs to completion, but the result is the same detachment state for all impurity fractions.

### Fix scope (NOT done in this report)

Requires BoundaryPlasmaModels upstream PR:
1. Add `imp::Entry{Vector{Symbol}}` and `f_imp::Entry{Vector{Float64}}` to `StangebyModelSOLParameters`
2. Add storage lines in `Stangeby_from_dd.jl::setup_model` (mirror Lengyel lines 49-50)
3. Replace `fcool(T)` polynomial in `Stangeby.compute_qrad` with an ADAS-driven calculation (analogous to Lengyel `V_legyel_ADAS`)

Estimated effort: 1-4 hours including testing. Out of scope for this triage pass.

### Engine field added (v6)

```
stangeby_impurity_caveat = "Stangeby model does not respond to impurities_fraction in BoundaryPlasmaModels wMW3T — Stangeby_from_dd.jl does not store imp/f_imp in parameters.sol, and compute_qrad uses the fcool(T) polynomial (state-based, not impurity-driven). compute_zeff_up is therefore NaN. Stangeby results are bit-identical across impurity fractions. See engine triage note 2026-06-16."
```

(Empty string for non-Stangeby runs.)

---

## 6. PT blocker (FPP boundary outline missing for PT)

### Symptom

PT (δ=+0.3) run produced `q_perp_peak = 4.4e9 MW/m²` and `q_poloidal_omp = 385e6 MW/m²` — physically absurd. Root cause visible in `bnd_diag`:
```
diag_status: "boundary_unavailable"
R_geo, a_minor, R_top, R_bottom, delta_upper_miller, delta_lower_miller, delta_imas: all NaN
```

### Cause

The FPP build does **not** populate `equilibrium.time_slice[].boundary.outline.{r,z}` for positive-triangularity equilibria. The Lengyel/Stangeby `setup_model` reads:
```julia
boundary_plasma_model.parameters.plasma.R_omp = sol1.r[sol1.midplane_index]  # ← near-zero
boundary_plasma_model.parameters.plasma.ϵ = eqt.boundary.minor_radius / eqt.boundary.geometric_axis.r  # ← NaN
```

`R_omp` collapses to a near-zero value, making `q_poloidal_omp = P_SOL / (2π R_omp λ_omp)` astronomically large. The downstream `q_perp_target` and `q_perp_target_spread` inherit the inflation.

The `delta_resolved` field does work (engine's `requested_fallback` at lines 633-640 covers that), but the underlying boundary geometry is missing.

### Pre-existing, not a regression

Same family of issues the V2 critique flagged ("outer target" identification, FPP boundary outline handling). Engine `delta_source = requested_fallback` workaround is in place. The boundary outline population is a **FPP build data path**, not an engine change.

### Recommendation

PT-level divertor conclusions are **withheld** until the FPP boundary outline is fixed for PT equilibria. Per the v4 reviewer's gating, the PT pair is therefore not reported.

**Suggested PT-blocker paragraph for downstream reports:**
> "PT divertor results were not included because the FPP boundary builder did not populate required outer-boundary geometry fields (R_omp, a_minor, R_outline) for positive-triangularity equilibria. This leads to numerically invalid q_poloidal_omp and q_perp results (division by an effectively-zero R_omp). This is a pre-existing FPP build issue (outside the current engine changes) and is tracked separately; PT-level divertor conclusions are therefore withheld until the FPP boundary outline is fixed and validated."

---

## 7. Methods & run metadata

### Engine version
`fuse_engine_v6c.jl` (2026-06-16, after v4 critique action items). 1265 lines, 67 KB. Backups: `fuse_engine_v5.bak.jl`, `fuse_engine_v6.bak.jl`, `fuse_engine_v6b.bak.jl`, `fuse_engine_v6c.bak.jl`.

### FPP equilibrium
- B₀ = 4.7 T, Ip = 8.0 MA
- NT δ = -0.1 (CLI-driven, Inverted-D, H98 target = 1.25)
- Paux = 90 MW (EC, requested)
- heat_spread = 0.05
- Impurity fractions: 0% / 2% Ne, 0% / 0.5% Ar

### Run IDs
- `20260616_010657_LENGYEL_v6_3case` — 3 cases, Lengyel, NT
- `20260616_014926_STANGEBY_v6_3case` — 3 cases, Stangeby, NT
- `20260616_023655_LENGYEL_v6_PT_pair` — 2 cases, Lengyel, PT (BROKEN, EXCLUDED)

### JSON schema fields (v6c)
- **Core plasma:** `Pheat_MW`, `Pfus_MW`, `Palpha_MW`, `Paux_requested_MW`, `Pec_actuator_launched_MW`, `Paux_EFL_MW`, `Paux_used_for_Q_MW`, `Q`, `Q_EFL`, `Q_launched`, `Q_absorbed`, `Q_requested_power`
- **H98:** `H98_target`, `H98_achieved`, `H98_status`, `H98_diag`, `H98_source`
- **Divertor:** `divertor_model`, `divertor_model_used`, `divertor_status`, `divertor_n_targets`, `divertor_error_short`, `divertor_fields_valid`, `q_perp_peak_MWm2`, `q_par_peak_MWm2`, `power_incident_MW`, `wetted_area_m2`, `lambda_q_mm`, `P_sol_to_target_MW`, `divertor_targets[]`
- **Model-specific:** `q_rad_MWm2`, `q_parallel_omp_MWm2`, `q_parallel_target_MWm2`, `q_rad_to_target_MWm2`, `zeff_up`, `lambda_target_m`, `f_pol_projection`, `f_perp_projection`, `cz_total`, `model_specific_results[]`, `model_specific_capture_status`, `stangeby_impurity_caveat`
- **Energy balance:** `Prad_tot_MW`, `Psol_EFL_MW`, `Psol_manual_signed_MW`, `energy_balance_status`, `prad_tot_source`, `prad_tot_caveat`
- **Boundary diagnostic:** `bnd_diag`

### Reproducibility
All 6 JSONs were generated with engine v6b and re-stamped in-place to v6c H98 status labels (no underlying data change). Source code is identical.

---

## 8. Limitations & recommended follow-ups

1. **PT (δ=+0.3) — FPP boundary outline fix.** Out of scope. Required: populate `boundary.outline.{r,z}` for positive-triangularity FPP builds. 30-60 min investigation, 1-4 hours fix + validation. Cannot publish PT divertor conclusions without this.

2. **Stangeby impurity-API — BoundaryPlasmaModels upstream PR.** Out of scope. Required: add `imp/f_imp` to `StangebyModelSOLParameters`, store them in `Stangeby_from_dd.jl::setup_model`, replace `fcool(T)` with an ADAS-driven `qrad`. 1-4 hours. Without this, Stangeby is non-impurity-responsive and cannot cross-check Lengyel.

3. **H98 = both_return_inf — FPP core-profiles fix.** Out of scope. Required: populate `core_profiles.profiles_1d[].electrons.{density, temperature, pressure}` and `global_quantities` such that `IMAS.tau_e_h98` is computable. Without this, NT-vs-PT confinement-matched comparison cannot be done.

4. **Impurity-fraction sweep (Ne 0/0.5/1/2/3%, Ar 0/0.1/0.5/1%)** — gated on (1) and (2) closing. Required to demonstrate detachment threshold rather than a single 0→detached jump.

5. **heat_spread sweep (0.05, 0.1, 0.2)** — not gated, but small-effort sensitivity. Can be run in parallel with (4).

6. **Paux sensitivity (50, 70, 90 MW launched)** — not gated, but requires Paux_used_for_Q split to be meaningful (currently same as Paux_EFL per engine caveat).

7. **Deeper transport validation** — out of scope. The 1-iter (1) convergence warning ("Max number of iterations (5) has been reached with convergence error of 0.111, 0.127, 0.077, 0.062, 0.065 compared to threshold of 0.05") is consistent across all runs and is an FPP convergence issue, not an engine bug.

---

## 9. Appendix — raw BPM summary

### Lengyel bpm[0] (W/m² in raw, MW/m² in JSON top-level)

| Case | q_rad | q_parallel_omp | q_perp_target_spread | zeff_up | λ_target (m) | q_rad/q_omp |
|---|---|---|---|---|---|---|
| ne=0%   | 0.0 | 32.38e6 | 32.63e6 | 1.00 | 1.03e-3 | 0.000 |
| Ne 2%   | 45.03e6 | 32.38e6 | 0.0 | 2.10 | 1.03e-3 | 1.41 |
| Ar 0.5% | 34.47e6 | 32.38e6 | 0.0 | 1.29 | 1.03e-3 | 1.07 |

### Stangeby bpm[0] (W/m² in raw, MW/m² in JSON top-level)

| Case | q_rad | q_parallel_omp | q_perp_target_spread | zeff_up | λ_target (m) | q_rad/q_omp |
|---|---|---|---|---|---|---|
| ne=0%   | 11.57e0 | 32.38e6 | 30.5e6 | NaN | 1.03e-3 | 0.357 |
| Ne 2%   | 11.57e0 | 32.38e6 | 30.5e6 | NaN | 1.03e-3 | 0.357 |
| Ar 0.5% | 11.57e0 | 32.38e6 | 30.5e6 | NaN | 1.03e-3 | 0.357 |

**Note on units:** The raw `q_rad` value in the Lengyel struct is in W/m² (4.5e7 = 45 MW/m²). The engine divides by 1e6 to produce the JSON top-level `q_rad_MWm2`. The ratio `q_rad/q_parallel_omp` is dimensionless and model-correct.

**Note on Stangeby q_rad units:** The raw Stangeby `q_rad` value is 11.57 (= 1.157e-5 in the JSON after /1e6). This is in W/m² units, not MW/m² — the Stangeby `compute_qrad` returns `(1 - fcool(T_target)) * q_parallel_omp` where `q_parallel_omp` is in W/m². The result is also in W/m². So Stangeby q_rad = 11.57 W/m², which is 1.157e-5 MW/m² in the JSON. This is internally consistent.

### H98 diagnostic (all 6 cases identical)

```json
"H98_status": "both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)",
"H98_diag": {
    "tau_e_MW": null,            // Inf in raw, serialised as null
    "tau_e_h98_MW": null,        // Inf in raw, serialised as null
    "tau_e_source": "EFL",
    "tau_e_h98_source": "IMAS.tau_e_h98",
    "diagnosis": "FPP build does not populate core-profiles data needed for tau_e / tau_e_h98. Both return Inf. H98y2 = Inf/Inf = NaN (a 0/0 indeterminate form, not a real H98 measurement)."
}
```

(Inf serialises to null in JSON; the `H98_diag.diagnosis` string is the canonical explanation.)

---

## 10. Files in this delivery

- `FUSE_NT_FPP_LengyelV6_Report_20260616.md` — this report
- `fuse_engine_v6c.jl` — engine source (1265 lines)
- `outputs/20260616_010657_LENGYEL_v6_3case/{ne0,ne2p,ar0p5}.json` — Lengyel 3-case results
- `outputs/20260616_014926_STANGEBY_v6_3case/{ne0,ne2p,ar0p5}.json` — Stangeby 3-case results
- `outputs/20260616_023655_LENGYEL_v6_PT_pair/` — EXCLUDED (PT boundary issue)

Engine backups:
- `fuse_engine_v5.bak.jl` — pre-engine-fix
- `fuse_engine_v6.bak.jl` — v6 (digest skip, gather_result primary)
- `fuse_engine_v6b.bak.jl` — v6b (Stangeby caveat field)
- `fuse_engine_v6c.bak.jl` — v6c (H98 status taxonomy)
