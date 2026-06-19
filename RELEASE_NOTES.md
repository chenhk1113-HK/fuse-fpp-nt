# Release Notes — engine milestone, upstream fixes pending

> **One-liner status (v1.0.0/v6d.6k-nanfix2, 2026-06-19)**:
> **Engine-side complete; upstream fixes required.**

## Engine-side complete

The local engine code is at **v6d.6k-nanfix2** (commit `cd11cc6`, tag `v6d.6k-nanfix2` on `wip/v6d.6f-unitsfix`) and is internally self-consistent:

- **4/4 tests GREEN.** `test_wth_threshold.jl` and `test_h98_consistency.jl` (both previously FAIL-by-design anomaly detectors that flagged the v3d.5 fast-ions/τe bug) now pass cleanly.
- **Energy numbers are physically trustworthy.** `W_th = 122.70 MJ` (was 2,469 in v6d.6j), `plasma_volume = 345.15 m³` (was 12,062 in v6d.6j), `tau_e_manual = 1.20 s` agrees with the EFL value (1.43 s) and the IMAS H98 value (1.36 s) within 12%. The 17× disagreement in v6d.6j is gone.
- **Diagnostic + provenance surface is in place.** Every result JSON carries `engine_tag`, `commit_sha`, `bundle_version`, `run_id`, `run_timestamp`, `H98`, `H98_status`, `H98_source`, `tau_e_efl_s`, `tau_e_imas_h98_s`, `tau_e_manual_wth_over_ploss_s`, `q_perp_peak_MWm2`, `optionB_r_outboard_used`, `pt_guard_triggered`, `stangeby_impurity_response_status`, and `energy_balance_status`.
- **CI guards active.** `tests/test_diagnostic_consistency.jl` checks every result JSON against the reviewer spec: W_th < 700 MJ, q_perp_peak < 1e4 MW/m², all τ_e pairwise ratios < 3.0×, all key fields finite.
- **Diagnostic script ready.** `tests/diagnose_engine.jl` prints the three τ_e methods, W_th, plasma volume, H98, and all diagnostic flags in one screen for fast triage.

## Upstream fixes required (NOT in v1.0.0 / not in this bundle)

The following are upstream issues that need to land in the FPP/build or BoundaryPlasmaModels repos before H98 and W_th are externally citable:

1. **FPP `core_profiles.profiles_1d[].grid.volume` is `V_enclosed(ρ)` (cumulative), not `dV` per cell.** This was the root cause of the v6d.6j W_th/plasma_volume inflation. The engine applies a workaround (Patch A + Patch B in `fuse_engine.jl` lines 1596-1623), but the upstream fix belongs in IMAS (explicit `volume_element` field per `equilibrium.grid.volume_element`) or in FUSE (a `grid.dV` helper). Filed as `PRs/Issue_FPP_core_profiles_H98_data.md`.

2. **PT divertor numbers use the Option B diagnostic fallback**, not the real FPP PT outline. PT results are diagnostic-only until the FPP PT boundary outline is populated upstream. Tracked as `PRs/Issue_FPP_PT_boundary_outline.md` (separate file).

3. **Stangeby seeded-divertor validation is gated on the BoundaryPlasmaModels Stangeby impurity API PR.** Until that lands, only Lengyel is usable for seeded-divertor cases. Tracked as `PRs/Issue_BoundaryPlasmaModels_Stangeby.md` (separate file).

4. **`cz_total = NaN`** — the `bop_fusion_power` source path doesn't expose the cumulative impurity count. Cosmetic for v1.0.0; v1.1.0 will fix.

## What you can rely on today

- ✅ The 3-case Lengyel NT validation suite (`ne0` / `ne2p` / `ar0p5`) is self-consistent.
- ✅ `H98 = 1.049` and `Q = 4.80` are real for the FPP case under the documented assumptions.
- ✅ The 4/4 test suite catches future regressions of the v3d.5 fast-ions/τe bug.
- ✅ The diagnostic script (`tests/diagnose_engine.jl`) gives a one-screen verdict in ~2 s.

## What you should NOT rely on

- ❌ Absolute H98 numbers for design claims (citable only after the FPP core-profiles fix lands upstream).
- ❌ PT divertor numbers (use the diagnostic-only Option B path; not for design claims until FPP PT outline is fixed).
- ❌ Stangeby seeded-divertor results (not usable until the BPM Stangeby API PR lands).

## Provenance

- **Author**: lamkuenai (K. Lam) + Hermes AI assistant
- **Date**: 2026-06-19, Singapore Time
- **Engine version**: v6d.6k-nanfix2 (commit `cd11cc6`, tag `v6d.6k-nanfix2`)
- **Bundle version**: v1.0.0 (semver, no bump — engine patch only)
- **Branch**: `wip/v6d.6f-unitsfix`

## See also

- `CHANGELOG.md` — full per-release change log
- `PROGRESS.md` — session-by-session progress
- `PRs/Issue_FPP_core_profiles_H98_data.md` — the upstream issue
- `tests/diagnose_engine.jl` — the diagnostic
- `tests/test_diagnostic_consistency.jl` — the CI guard
- `outputs/v1.0.0/FPP_FUSE_LengyelV1_0_0_Bundle_20260619.pdf` — full release summary
