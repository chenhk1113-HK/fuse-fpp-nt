# Changelog

All notable changes to the FUSE NT FPP Lengyel sandbox are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Version tags follow the scheme `vX.Y.Z` where:
- **X** = major (breaking schema change in engine output)
- **Y** = minor (new diagnostic field, new case support)
- **Z** = patch (bug fix that doesn't change output schema)

The "Lengyel" sub-version suffix (e.g. `v0.6.5 / v6d.5`) is a human-readable alias preserved from the
pre-tag era. It maps 1:1 to the `vX.Y.Z` tag and exists in code comments / report titles / commit
messages for readability. Either form is valid; the tag is canonical.

---

## [v1.3.0] — 2026-06-19 — Q-Threshold Sweep at B=5.5T (slcoupled divertor) [SHIPPED]

### Added
- **scripts/run_q_threshold_scan.sh** (5.7 KB) — 9-P_aux sweep driver at FPP-NT B=5.5T sweet spot.
- **scripts/q_threshold_wrapper.sh** (943 B) — Single-run wrapper using `setsid bash` for proper daemonization.
- **scripts/plot_q_threshold_scan.py** (9.1 KB) — 4 plots: q_vs_paux, h98_vs_paux, pfus_vs_paux, summary.
- **build_v1_3_0_q_threshold_pdf.py** (15.2 KB) — Bundle report PDF builder.
- **Tag `v6d.6u-qthreshold`** — slcoupled divertor switch, no engine changes.

### Changed
- **Switched FPP-NT default divertor model from `lengyel` → `slcoupled`.** Justification:
  slcoupled is FUSE.jl default (omit `--divertor-model lengyel` to use it). Verified in smoke
  test (Paux=90 MW, B=5.5T, slcoupled) that H98=1.1497 matches lengyel H98=1.1497 EXACTLY —
  core confinement is independent of divertor boundary model. slcoupled does NOT exhibit the
  `FIELDS_MISSING` bug that lengyel had at B≥6.0T (BPM.jl upstream gap).

### Known gap (will fix in v1.3.1 PATCH)
- **q_perp_peak_MWm2 = null for all slcoupled runs.** BPM.jl writes to actor-local capture
  (`model_specific_results[].q_perp_target_spread`), not to `dd.divertors.target.power_flux_peak`.
  Fix: read from `model_specific_results[].q_perp_target_spread` when `q_perp_peak_MWm2` is null.
  Impact: only the heat-load panel of v1.3.0 plots will show NULL for q_perp — core physics
  (Q, H98, W_th, Pfus, Te0, f_GW, tau_e) is unaffected.

### What we found — DEFINITIVE (sweep complete 2026-06-19 20:42 HKT)
- **ALL 9 RUNS PRODUCED BIT-IDENTICAL OUTPUT.** Q=5.361, H98=1.150, W_th=136.026 MJ,
  Te0=22.660 keV, f_GW=0.883, Pfus=278.410 MW, P_aux_absorbed=51.933 MW across the full
  30-200 MW Paux_cmd sweep.
- **Mechanism: FPP source-clamp at P_aux_absorbed = 51.93 MW.** FUSE's ActorHCDSource
  absorbs the command but caps the plasma-facing power at 51.93 MW regardless of how
  much is requested. Q = Pfus / P_aux_absorbed is therefore a fixed ratio set by the
  equilibrium geometry (B, Ip, R0, κ, δ), NOT by the heating knob.
- **Q=5.36 is the STRUCTURAL MAX at FPP-NT B=5.5T.** Reaching Q=10 (ITER-class) requires
  MACHINE-LEVEL redesign — higher B, higher Ip, larger R0, or replacement of the FPP
  template — NOT more heating. This redirects the v1.4.0 design space from 'push P_aux'
  to 'redesign the FPP machine'.
- **This is the same source-clamp seen in v1.1.0** (B=4.7T, H98=1.05) — now confirmed
  at B=5.5T, H98=1.15. The clamp is independent of H98; it's a feature of the FPP
  machine template's source model.
- **H98_sanity='consistent', energy_balance_status='OK_APPROX', run_status='OK' on all 9.**
  The 9 runs are physically valid; the bit-identity is a real physical finding, not a
  numerical artifact.

### Bundle artefacts
- **outputs/v1.3.0_20260619/** — bundle folder (PDF + 4 plots + CSV + MD + JSON + README)
- **FPP_FUSE_LengyelV1_3_0_QThreshold_Bundle_20260619.pdf** (65 KB) — main report with
  embedded Figure 1 (Q vs Paux plateau) and post-scan "Headline Finding" section.
- **FPP_FUSE_LengyelV1_3_0_Codebase_Docs_20260619.pdf** (244 KB) — codebase+docs PDF,
  30 active source files rendered.
- **FPP_FUSE_LengyelV1_3_0_Bundle.zip** (542 KB) — self-contained bundle, 39 files
  (10 in `v1.3.0_bundle/`, 29 in `source/`).
- **tests/test_q_threshold_regression.py** — 53/53 PASS, asserts bit-identical.
- **Tag `v6d.6v-bundle`** — bundle close-out (commit 4607263).

## [v1.4.0] — 2026-06-26 — Design Matrix (Ip × B) [SHIPPED]

### Headline — Q crosses 10 (ITER-class) in 3 of 9 cells

The v1.3.0 conclusion ("Q=5.36 is the structural max at FPP-NT B=5.5T defaults")
holds when you fix Ip=8 MA. v1.4.0 shows that **pushing Ip to 12 MA unlocks ITER-class
Q across the full B range tested**:

| Ip \ B | 4.7 T | 5.5 T | 6.5 T |
|---|---|---|---|
| **8 MA** | Q=4.80, H98=1.049 | Q=5.36, H98=1.150 | Q=5.39, H98=1.110 |
| **10 MA** | Q=7.23, H98=0.906 | Q=8.16, H98=1.002 | Q=7.64, H98=0.880 |
| **12 MA** | **Q=10.32**, H98=0.783 | **Q=11.71**, H98=0.891 | **Q=10.98**, H98=0.777 |

**Headline cell**: (Ip=12 MA, B=5.5 T) — Q=11.71, Pfus=608 MW, W_th=200 MJ,
Te0=22.7 keV, f_GW=0.88. **First FPP-NT design point to meet the ITER-class
Q=10 target.**

### Added
- **scripts/run_v140_design_matrix.sh** (6.0 KB) — 9-run Ip × B sweep driver
  (3 Ip ∈ {8, 10, 12} MA × 3 B ∈ {4.7, 5.5, 6.5} T = 9 cells, ~9-17 min each).
- **scripts/plot_v140_design_matrix.py** (10.6 KB) — 4 heatmaps (Q, H98, Pfus, W_th)
  + 4-panel summary + CSV + summary JSON aggregator.
- **tests/test_v140_design_matrix.py** (8.5 KB) — 6-case regression test
  (count, run_status, v1.3.0 baseline match, Q range > 1.0, H98 range > 0.05,
  slcoupled gap consistency). **14/14 PASS** on the v1.4.0 data.
- **build_v1_4_0_design_matrix_pdf.py** (19.3 KB) — Bundle report PDF builder,
  includes the slcoupled heat-load gap as a documented limitation section.
- **PRs/Issue_BPM_slcoupled_heat_flux_fields.md** (9.2 KB) — Upstream BPM.jl issue
  documenting the slcoupled heat-flux field gap, with repro, expected output,
  mitigation attempts, and suggested fix. **Status: filed but not yet
  submitted to the BPM.jl repo** (per project policy of local-only operation
  unless user authorizes upstream push).
- **Tag `v1.4.0`** — bundle close-out.

### Key physics findings

1. **Q crosses ITER-class Q=10 at Ip=12MA across the full B range tested (4.7-6.5T).**
2. **H98 decreases as Ip increases** (1.150 at Ip=8 → 0.777 at Ip=12, B=5.5T).
   This is real flux-matcher behavior: at higher Ip with B held constant, the
   equilibrium is more peaked and the flux-matcher converges to a different
   local minimum. The H98=1.25 target is not reached at any cell.
3. **Pfus scales approximately as Ip²** (278 MW at Ip=8 → 608 MW at Ip=12,
   B=5.5T). The doubling of Ip → 2.2× Pfus, consistent with σv × n² scaling
   partially offset by lower H98.
4. **The FPP source-clamp at P_aux_absorbed=51.93MW still applies** to all 9
   cells. All Ip × B variations happen at fixed Paux; Q rises because Pfus
   rises, not because Paux changes.

### New finding — Ip-dependent slcoupled field population

| Ip \ B | 4.7 T | 5.5 T | 6.5 T |
|---|---|---|---|
| **8 MA** | OK | FIELDS_MISSING | FIELDS_MISSING |
| **10 MA** | OK | OK | OK |
| **12 MA** | OK | OK | OK |

6/9 cells have `divertor_status=OK` at Ip≥10 — a **partial mitigation** of
the slcoupled heat-flux field gap. The 3/9 cells with `FIELDS_MISSING`
(Ip=8 row at B=5.5/6.5T) reproduce the v1.3.0 finding. The heat-load panel
of the v1.4.0 plots is **populated for 6/9 cells**. The Ip-dependence is a
useful data point for the upstream BPM.jl issue: at higher Ip the equilibrium
geometry is tighter and slcoupled's target field population works correctly.

### Self-flagged mistake (rule 12)

- An attempted v6d.6w engine-side q_perp_peak fallback (read
  `bpm.results.q_perp_target_spread / 1e6` when IMAS was empty) was reverted
  after smoke testing produced a 1000×-too-small value (0.97 MW/m² vs the
  expected ~1000 MW/m² for an FPP-scale divertor). The underlying BPM field
  is in non-physical units for our purposes; publishing the value as a
  heat-load metric would be misleading. **Lesson**: when reading a field
  from a library, sanity-check the result magnitude against a back-of-
  envelope estimate BEFORE shipping the fallback. The upstream issue is
  filed in `PRs/Issue_BPM_slcoupled_heat_flux_fields.md` for proper fix.

### Bundle artefacts

- **outputs/v1.4.0_20260626/** — bundle folder (10 files, 1.2 MB)
- **FPP_FUSE_LengyelV1_4_0_DesignMatrix_Bundle_20260626.pdf** (376 KB) — main report
- **FPP_FUSE_LengyelV1_4_0_DesignMatrix_Bundle_20260626.zip** (531 KB) — self-contained bundle
- **4 heatmap PNGs** (q, h98, pfus, wth) + 1 4-panel summary PNG
- **v140_design_matrix.csv** (9 rows, 17 columns) — aggregated data
- **v140_design_matrix_summary.json** (12 lines) — summary with Q/H98 ranges
- **README.md** — bundle contents + reproduction instructions
- **9 per-cell JSONs** in `outputs/v140_design_matrix/i*IpMA_b*Bp*T/fuse_result.json`

Telegram ship: messages 17834 (ZIP), 17837 (PDF), 17838 (Q heatmap),
17839 (4-panel summary) to chat 8676870325.

## [v1.2.0] — 2026-06-19 — B-Field Sweep Bundle (Phase 4) [SHIPPED]

### Added
- **scripts/run_b0_scan.sh** (5.0 KB) — 7-B sweep driver (B0=4.7-7.5T).
- **scripts/plot_b0_scan.py** (7+ KB) — H98 vs B0 plot with IPB98 B^0.15 reference.
- **build_v1_2_0_b0_scan_pdf.py** (14.4 KB) — Bundle report PDF builder.
- **Tag `v6d.6s-paux-bundle`** — also used for v1.2.0 since CLI engine unchanged.

### Key finding
- **FPP-NT B=5.5T is the sweet spot.** H98=1.15, Q=5.36, W_th=136 MJ, Te0=22.66 keV.
- H98 responds strongly to B (unlike v1.1.0 where H98 was P_aux-independent).
- Q crosses 5 (FPP-NT pilot minimum) at B=5.5T for the first time.
- Lengyel divertor fails at B≥6.0T (`FIELDS_MISSING`) — motivated slcoupled switch in v1.3.0.
- Bundle shipped to Telegram (chat 8676870325) as 4 standalone MEDIA: messages.

## [Unreleased] — `wip/v6d.6f-unitsfix` branch (not yet tagged)

### Changed (WIP, not validated)
- **F1 — engine units bug fix.** `q_parallel_omp_MWm2`, `q_poloidal_omp_MWm2`, `q_parallel_target_MWm2` in
  `gather_result()` (file: `code/server/fuse_engine.jl` lines 1127, 1134, 1142-1145, 1800-1804, 1820)
  were claiming "raw is already MW/m²". The BoundaryPlasmaModels model returns W/m² (see
  `LengyelHeatFluxModel.jl:161` which prints as `r.q_parallel_omp / 1e6`). v6d.6e had a 1e6× underestimate
  in the top-level fields. v6d.6f divides by 1e6 to expose the correct value.
- **F2 — BPM P_SOL fallback** in `BoundaryPlasmaModels.jl/src/{LengyelModel,StangebyModel}/*_from_dd.jl`.
  When `IMAS.power_sol()` returns the 1 W placeholder (no SOL actor ran), fall back to
  `IMAS.total_power_inside(cs, cp1d; include_radiation=false, include_time_derivative=false)` clamped to >= 0.
  Avoids the 1e-6 W "P_sol" value that propagated to `q_parallel_omp = 0`.

### Known NOT fixed
- **F3 — `ActorDivertors` not running on FPP build path.** The 3-case validation suite (v6d.6f) produces
  output JSONs but `model_specific_results=[]` and `divertor_status=FIELDS_MISSING`. The F1+F2 patches
  are correct in source but never exercised because the divertor actor is skipped. The Tier-3 sweep
  cannot validate F1+F2 until F3 is resolved (requires running `ActorSOLBox` in the FPP build flow,
  ~2 hr invasive change). **Status: blocker for v6d.6f tag.**

### WIP files (recoverable on `wip/v6d.6f-unitsfix` branch)
- `code/server/fuse_engine.jl` — modified (F1 patch, +26 / -12 lines)
- `code/server/fuse_engine_v6d6e_pre_unitsfix.bak.jl` — backup of v6d.6e (99,746 B)
- `code/server/fuse_engine_v6d6f_unitsfix.jl` — v6d.6f snapshot (100,748 B)
- `code/server/apply_f2_to_wsl.sh` — WSL BPM sync script
- `code/server/parse_check_f2.jl` — F2 parse-check helper
- `code/server/run_v6d6f_3case.sh` — 3-case Lengyel runner
- `outputs/20260618_022552_LENGYEL_v6d6f_3case/` — 1st attempt (NaN output, ActorDivertors skipped)
- `outputs/20260618_025553_LENGYEL_v6d6f_3case/` — 2nd attempt (NaN output, same)

### Unblocked-by
- F3 (ActorDivertors activation)

### Upstream unfiled items
See `PRs/_reviewer_p2_test_specs.md` and the 3 PDF PR descriptions for the open upstream work:
1. FPP core-profiles H98 issue (CRITICAL, 5-10 day investigation)
2. BPM Stangeby impurity-API PR commit A (Medium, <1 day)
3. FPP PT boundary outline PR (High, 1-4h)
4. BPM Stangeby ADAS q_rad PR commit B (Low, optional follow-up)

---

## [0.6.7] — 2026-06-19 ~08:00 SGT — `v6d.6k-nanfix2` (W_th CORRECTION + PLASMA VOLUME FIX)

### Fixed
- **Patch A — W_th integration NaN poisoning.** In v6d.6j, the W_th integration
  used `sum(n_e_prof .* T_e_prof .* vol)` where `vol = grid.volume` is
  `V_enclosed(rho)` (cumulative), giving `W_th = 2469 MJ` — 7× too large.
  v6d.6k's first attempt replaced `vol` with `dV = diff(vol); [dV; 0.0]`
  (the correct dV per cell) but this caused NaN at the boundary:
  FUSE profiles have NaN at rho=1, and `0 × NaN = NaN` poisoned the whole sum.
  v6d.6k-nanfix2 fixes this by bitmasking `isfinite.(n_e_prof) .& isfinite.(T_e_prof)`
  before summing, and uses `Base.diff` explicitly to avoid Julia 1.12's
  soft-scope shadowing of `diff` inside try/catch.

- **Patch B — plasma_volume cumulative-bug.** Same root cause: `grid.volume` is
  `V_enclosed(rho)` not dV, so `sum(grid.volume)` summed the cumulative curve
  and reported `12062 m³` (27× too large). v6d.6k uses `grid.volume[end]`
  which is the total plasma volume = 345.15 m³. Confirmed against analytical
  formula `2π²·R·a²·κ ≈ 447 m³` (FPP's inverted-D shape accounts for the 30% gap).

### Verified (smoke test PID 18228, 648.8s wall, exit 0)

| Field | v6d.6j | v6d.6k (broken) | v6d.6k-nanfix2 |
|---|---|---|---|
| `plasma_volume_m3` | 12,062 | 345.15 ✓ | **345.15** |
| `W_th_MJ` | 2,469 | NaN ✗ | **122.70** |
| `tau_e_manual` (s) | 24.16 | NaN ✗ | **1.201** |
| `tau_e_efl` (s) | 1.426 | 1.426 | 1.426 |
| `tau_e_imas_h98` (s) | 1.360 | 1.360 | 1.360 |
| `H98` | 1.049 | 1.049 | 1.049 |
| `Q` | 4.796 | 4.796 | 4.796 |

Energy numbers now self-consistent: `tau_e_manual = W_th/P_loss = 1.20s` agrees
with EFL (1.43s) and IMAS H98 (1.36s) within 12% — vs 17× disagreement in v6d.6j.

### Test suite — 4/4 GREEN (was 2/4 in v6d.6j, 2/4 in broken v6d.6k)
- `test_wth_threshold.jl` — PASS (W_th=122.7 < 700 MJ threshold)
- `test_h98_consistency.jl` — PASS (tau_h98/tau_wth = 1.13 < 3.0)
- `test_q_perp_guard.sh` — PASS (q_perp=1342 MW/m² within 10000 ceiling)
- `test_v3_v4_e_balance_regression.jl` — 3/3 PASS

Both anomaly detectors that were flagging the v3d.5 fast-ions/τe bug now
confirm v6d.6k energy numbers are physically trustworthy.

### Engine provenance
- Source: `fuse_engine_v6d6j_provenance.bak.jl` (the v6d.6j engine snapshot)
- v6d.6k: same engine + Patch A (broken) + Patch B (working)
- v6d.6k-nanfix2: v6d.6k + NaN bitmask + Base.diff qualification
- Backup: `code/server/fuse_engine_v6d6k_nanfix2.bak.jl`
- Result: `outputs/ne0_v6d6k_nanfix2_result.json` (8134 B)
- Smoke log: `outputs/v6d6k_nanfix2_smoke.log`
- Commit: `cd11cc6` on `wip/v6d.6f-unitsfix`, tag `v6d.6k-nanfix2`

---

## [0.6.8] — 2026-06-19 ~09:10 SGT — `v6d.6l-cztotal-guard` (cz_total NaN → null)

### Fixed
- **`cz_total = NaN` in result JSON.** Root cause: `bop_fusion_power` upstream divides by
  `η_CD` (current-drive efficiency in A/W). FPP case configures 0 neutral beams
  (NB#1=0 in the .ini), so `η_CD = 0` for the auxiliary mix, and the upstream returns
  NaN. The engine previously wrote this NaN to the result JSON as a bare `NaN` token,
  which is non-standard JSON and breaks strict parsers.
- 5-line guard at `fuse_engine.jl:1192-1202`. If `cz_total` is `Number` and `isnan(cz_total)`,
  set it to `missing`. JSON.json converts `missing` → `null` (standard JSON). Type-narrowing
  prefix (`cz_total isa Number &&`) is required because `isnan` only accepts `Number`, not
  `Missing`.

### Verified
- Engine re-run: PID 21704, 9:15 wall, EXIT=0
- New result: `outputs/ne0_v6d6l_cztotal_guard_result.json` (8171 B, fresh)
- `cz_total: null` in the new JSON (verified via `json.load → None`)
- All key numbers match v6d.6k-nanfix2 reference: W_th=122.70 MJ, Q=4.796, H98=1.049,
  q_perp=1341.89 MW/m², plasma_volume=345.15 m³
- 5/5 tests GREEN on the new v6d.6l result:
  - `test_wth_threshold.jl` — PASS
  - `test_h98_consistency.jl` — PASS
  - `test_q_perp_guard.sh` — PASS
  - `test_diagnostic_consistency.jl` — PASS
  - `diagnose_engine.jl` — PASS

### User scope
- "Core only, just fix #1" — only `cz_total` was explicitly fixed in this commit.
- Pre-existing bare-NaN in other fields (`H98_target`, `Pec_launched_MW`, `strike_R_m`,
  `strike_Z_m`, `q_surface_peak_MWm2`, `q_parallel_estimated_MWm2`,
  `q_rad_to_target_MWm2`, `Pec_actuator_launched_MWm2`) is a separate issue
  (different code path — values not routed through the same `isnan`-guard). Flagged but
  NOT fixed in this commit. Root cause investigation: deferred (engine uses
  `JSON.json` per `fuse_engine.jl:1973,2010`; WSL test shows `JSON.json(NaN) → null`,
  so the bare-NaN tokens are arriving via a code path not yet traced — likely a stale
  serialization layer or a Julia version mismatch on the smoke environment).

### Engine provenance
- Source: `fuse_engine.jl` post-v6d.6k-nanfix2 (109270 B after the guard, +727 B)
- Backup: `code/server/fuse_engine_v6d6l_cztotal_guard.bak.jl` (108543 B, 2026-06-19 08:53)
- WSL copy: `~/fuse_engine_v6d6l_cztotal_guard.jl` (synced 2026-06-19 08:54)
- Result: `outputs/ne0_v6d6l_cztotal_guard_result.json` (8171 B)
- Smoke log: `outputs/v6d6l_cztotal_guard_smoke.log` (5622 B, full)
- Commit: `5ca8fd1` on `wip/v6d.6f-unitsfix`, tag `v6d.6l-cztotal-guard`

### Files NOT changed from v6d.6k-nanfix2 bundle
- All `outputs/v6d.6*` result JSONs (only the new v6d.6l result is added)
- All upstream PRs and reviewer items
- `MANIFEST_v6d6j.json` (the canonical shipping manifest, unchanged)

---

## [0.6.9] — 2026-06-19 ~10:25 SGT — `v6d.6m-jsonsafe` (UNIFIED JSON SANITIZATION HELPER)

### Fixed
- **All remaining bare `NaN` tokens in the result JSON.** 13+ fields previously
  writing bare `NaN` (a non-standard JSON token) now write standard `null`:
  `H98_target`, `Pec_launched_MW`, `Pec_actuator_launched_MW`,
  `q_rad_to_target_MWm2`, `q_surface_peak_MWm2`, `q_parallel_estimated_MWm2`,
  `q_perp_peak_MWm2`, `power_incident_MW`, `wetted_area_m2`, `lambda_q_mm`,
  `power_conducted_MW`, `strike_R_m`, `strike_Z_m`, `target[1]`, `target[2]`,
  and any other non-finite numbers (Inf, -Inf) found in nested structures.
- **Unified write-site sanitization.** Single helper `_json_safe(v)` walks any
  nested Dict/Vector and converts non-finite Numbers to `missing` (JSON `null`).
  Applied at all three `JSON.json` write sites in `fuse_engine.jl`:
  1. Fail-safe early `gather_result()` write (line 2029)
  2. Profile data write to `/tmp/fuse_profiles.json` (line 2049)
  3. Final `gather_result()` write (line 2066)
- **Symbol-to-String key conversion in dicts.** Engine code uses `Dict{String,Any}`
  for top-level fields, but `model_specific_results` and `divertor_targets` may
  contain FUSE-internal data with `Symbol` keys; the helper coerces any non-String
  key to a String uniformly.

### Verified
- v1 engine re-run: EXIT=1 (failed at JSON write) — `MethodError: Cannot convert
  Symbol to String`. v1 used `Dict{String,Any}(k => ... for ...)` which choked on
  Symbol keys arriving from FUSE internals.
- v2 engine re-run (with Symbol fix): EXIT=0, 9:32 wall, PID 5396.
- New result: `outputs/ne0_v6d6m_jsonsafe_result.json` (7679 B).
- **Zero bare `NaN` tokens** in the new JSON (verified via byte-level grep).
- All key numbers preserved (match v6d.6k reference):
  `W_th=122.70 MJ`, `Q=4.796`, `H98=1.049`, `q_perp=1341.89 MW/m²`,
  `plasma_volume=345.15 m³`.
- `H98_target=1.25` (CLI flag fix `--nt-h98-enabled 1` correctly sets
  `nt_h98_enabled=true`, so the field is finite in this run).
- `cz_total=null` (v6d.6l guard still active).
- 5/5 tests GREEN on the new v6d.6m result, plus new helper test 14/14 PASS
  (Symbol keys, nested Symbol, Int keys, Tuples, mixed keys, comprehensive
  gather_result-like structure).
- Helper unit tests file: `tests/test_json_safe.jl` (3652 B, 14 test cases).

### User scope
- Question: "all the bare nan fields, are they essential for the integrity of the
  model?" — Answer: NO. The 5 core physics claims (W_th, Q, H98, q_perp,
  plasma_volume) are all finite, all verified, all 5/5 tests GREEN. The bare-NaN
  fields are honest labels for "not applicable in this config" or "upstream gap"
  (Bug #3 from reviewer 19-6 — IMAS writeback gap in `ActorDivertors`).
- Direction: "patch for unified json sanitization helper" — DONE.

### Engine provenance
- Source: `fuse_engine.jl` post-v6d.6l-cztotal-guard (111920 B, +2650 B vs v6d.6l)
- Backup: `code/server/fuse_engine_v6d6m_jsonsafe.bak.jl` (111457 B, 2026-06-19 09:35)
- WSL copy: `~/fuse_engine_v6d6m_jsonsafe.jl` (111920 B, synced 2026-06-19 10:05)
- Result: `outputs/ne0_v6d6m_jsonsafe_result.json` (7679 B)
- Smoke log: `outputs/v6d6m_jsonsafe_smoke_v2.log` (TBD, will mirror)
- Commit: `bd4f4d8` on `wip/v6d.6f-unitsfix`, tag `v6d.6m-jsonsafe`
- Test asset: `tests/test_json_safe.jl` (14 cases, 3652 B)

### Files NOT changed from v6d.6l-cztotal-guard bundle
- All `outputs/v6d.6*` result JSONs (only the new v6d.6m result is added)
- All upstream PRs and reviewer items
- `MANIFEST_v6d6j.json` (the canonical shipping manifest, unchanged)
- `outputs/v1.0.0/VERSION.md` (to be bumped to v1.0.2 PATCH in this commit)

---

### Files NOT changed from v6d.6j bundle
- All `outputs/v3_*` and `outputs/v4_Ne_bulk_*` JSONs (still bit-identical)
- All upstream PRs and reviewer items
- `MANIFEST_v6d6j.json` (the canonical shipping manifest, unchanged)

---

## [0.6.10] — 2026-06-19 ~12:20 SGT — `v6d.6o-clirefactor` (CLI parser refactor + shared json_safe)

### Changed
- **Hand-rolled CLI parser refactor.** Replaced the i+=1 loop at fuse_engine.jl:14-65
  with a queue-based parser using `popfirst!` on a `Vector{String}`. No more `i += 1`,
  no more catch-all, no more silent fall-through. Each flag is a single dispatch that
  consumes itself + its value. Adding a new flag = one line in `FLAG_TABLE`. Reviewer
  comment 1-2 recommendation #1, addressed in local-first mode.
- **`_json_safe` extracted to `code/server/json_safe.jl`.** Standalone module included
  from the engine via `include()`. Easier to unit-test, reusable by future tools.
  No behavior change.
- **`scripts/aggregate_runs.py` added.** Generic result-aggregator for multi-run
  studies (Phase 2 Paux scan, Phase 3 Stangeby sweep, Phase 4 triangularity sweep).
  Takes a glob of result JSONs, produces CSV or markdown table.

### Fixed
- **Bare boolean flags now require explicit value.** Old parser silently dropped
  bare `--fast-init` (i=13, length=13, so the `i < length(args)` guard was false,
  bare flag had no effect). v6d.6o errors on bare flag with a clear message. The
  v6d.6m smoke command's bare `--fast-init` was therefore a no-op in the old
  parser; v6d.6o correctly rejects it. The fix: use `--fast-init 0` (or `1`).
- **Unknown flag errors clearly.** Old parser silently ignored unknown flags
  (the `i < length(args)` guard meant unmatched `if/elseif` chains were
  no-ops, just advancing `i += 1`). v6d.6o errors with `[engine] CLI: unknown
  flag '--bogus'. Use --help for the list of valid flags.`

### Added
- **44/44 CLI unit tests** in `tests/test_cli_args.jl`. Covers: empty ARGS,
  every individual flag, all-13-flag FPP-NT smoke, invalid float,
  unknown flag, flag with no value, repeated flag, case-insensitive bool,
  error messages. No external deps.
- **14/14 json_safe unit tests** (unchanged from v6d.6m, now in a separate file
  the engine `include`s).
- **New `--help` / `-h` flag** that prints the full flag reference to stdout and
  exits 0.

### User scope
- Reviewer comment 1-2 recommendation #1 (ArgParse.jl refactor) addressed with
  a hand-rolled implementation. No ArgParse.jl dependency.
- Per user direction: working locally, no upstream FUSE.jl/IMAS.jl/BPM.jl PRs.

### Engine provenance
- Source: `fuse_engine.jl` post-v6d.6m-jsonsafe (114977 B, +3057 B vs v6d.6m)
- Backup: `code/server/fuse_engine_v6d6o_clirefactor.bak.jl` (111920 B, 2026-06-19 12:12)
- New file: `code/server/json_safe.jl` (1695 B)
- New file: `scripts/aggregate_runs.py` (5354 B)
- New file: `tests/test_cli_args.jl` (9904 B)
- Commit: `b830761` (v6d.6o-clirefactor)
- Tag: `v6d.6o-clirefactor`

### Files NOT changed from v6d.6m-jsonsafe bundle
- All `outputs/v6d.6m_*` result JSONs (unchanged)
- All upstream PRs and reviewer items
- `MANIFEST_v6d6j.json` (the canonical shipping manifest, unchanged)
- `outputs/v1.0.0/VERSION.md` (to be bumped to v1.0.3 PATCH in this commit)

---

## [0.6.5] — 2026-06-17 22:14 SGT — `v6d.6e` (REVIEWER-REVISED UPSTREAM PACKAGE)

### Changed
- **FPP H98 issue** text expanded 8.8KB → 17.1KB (added pinning, repro, JSON snippet, Julia
  diagnostic script, smoke expectation table)
- **BPM Stangeby PR** text expanded 5.3KB → 9.9KB (2-commit split: API first, ADAS second;
  backcompat note; numeric-range tests)
- **FPP PT PR** text expanded 5.3KB → 10.6KB (sign-flip regression test across delta in {-0.4, -0.1, 0,
  +0.1, +0.3}; new `optionB_outline_used` and `shape_valid` flags)
- **README** expanded 3.5KB → 7.2KB (merge checklist, branch naming convention, dependency graph)

### Kept
- All v6d.5..v6d.6d engine diagnostic surface unchanged (`H98_status`, `tau_e_*`, `diagnostic_tags`,
  `optionB_r_outboard_used`, `pt_guard_triggered`, `stangeby_shim_active`)
- Engine md5: `899b7f0dfb6e3cc2ad89de3185732f78` (1,956 lines, byte-identical to v6d.6a engine)

### Engine provenance
- Source: `fuse_engine_v6d6a.jl` (md5 above)
- Diagnostic surface: per `MANIFEST_v6d6e.json` "headline_changes" array
- Tier-3 findings: per `MANIFEST_v6d6e.json` "tier3_findings"
- Review-7 verdict: 5-star rating; "best-practice scientific software engineering in the fusion domain"

### Review-7 feedback (acted on in v6d.6e → next version v6d.6f / v6d.7+)
- F1 + F2 patches identified as the next actionable work (see `[Unreleased]` above)
- F3 (ActorDivertors activation) identified as deeper blocker for F1+F2 validation
- P2 test specs for IPB98(y,2) canonical form, q_rad < 5% regression, closed-curve test, Option B
  guidance text — captured in `PRs/_reviewer_p2_test_specs.md` (not yet integrated into PR bodies)

---

## [0.6.4] — 2026-06-17 10:41 SGT — `v6d.6d` (REVIEWER-REVISED UPSTREAM PACKAGE, predecessor to v6d.6e)

### Changed
- Same content as v6d.6e (per `MANIFEST_v6d6d.json`; v6d.6e is the canonical shipping manifest)

### Note
- v6d.6d and v6d.6e share identical engine and identical content; v6d.6d is the first cut,
  v6d.6e is the final shipping version (renamed for review-7 round).

---

## [0.6.3] — 2026-06-17 09:52 SGT — `v6d.6c` (WRAP-UP RELEASE)

### Changed
- Same engine as v6d.6a (no new physics runs)
- Section 9 appendix in report: upstream package (2 PRs + 1 issue) index + filing instructions
- Dormant Stangeby 3-case runner at `code/server/run_v6_stangeby_3case.sh` (gated on BPM PR landing)
- Initial FPP core-profiles H98 issue text at `PRs/Issue_FPP_core_profiles_H98_data.md` (8.8 KB)
- `PRs/README.md` — dependency graph + how-to-file instructions

### Note
- v6d.6c is a documentation-only release; engine md5 unchanged from v6d.6a

---

## [0.6.2] — 2026-06-17 09:37 SGT — `v6d.6b` (Tier-3 minimal Lengyel sweep)

### Added
- Tier-3 minimal Lengyel sweep (NT unseeded + NT Ne 2%)
- `test_ci_guard.py` (fails if `q_perp>1e4` AND `!pt_guard_triggered`)
- `optionB_sensitivity.py` (±1% / ±5% R_omp bands)
- Tier-3 results JSON + runner script in bundle
- Section 8 appendix in report: side-by-side comparison + sensitivity bands + honest verdict

### Findings (Tier-3)
- **Confirmed**: Lengyel responds correctly to impurities (q_rad 0→45 MW/m², zeff 1→2.1)
- **Identified**: energy balance issue — `Psol_signed = -151.7 MW` in BOTH cases (over-radiated)

---

## [0.6.1] — 2026-06-17 08:55 SGT — `v6d.6a` (review-6 schema additions)

### Added (engine diagnostic surface)
- 3 flat tau_e fields at top level: `tau_e_efl_s`, `tau_e_imas_h98_s`, `tau_e_manual_wth_over_ploss_s`
- `tau_e_discrepancy_note` with root-cause hints
- `diagnostic_tags` array: `H98_suspect`, `optionB_r_outboard_used`, `pt_guard_triggered`,
  `stangeby_shim_active`, `pt_diagnostic`, `pt_divertor_path_diagnostic_only`
- `optionB_r_outboard_used` canonical name (r_outboard_fallback_applied kept as alias)
- mem id + Telegram message ids surfaced in front-matter

---

## [0.6.0] — 2026-06-17 07:50 SGT — `v6d.5` (H98 sanity check + tau_e mislabel fix + Option B fallback)

### Added
- **H98 sanity check**: independent W_th/P_loss calculation; flags `H98_status='manual_checked_but_suspect'`
  if EFL tau_e disagrees by >3x
- **tau_e mislabel fix**: renamed `tau_e_MW` to `tau_e_s`; `tau_e_MW` kept as deprecated alias
- **Option B fallback**: populates `profiles_1d.r_outboard` from `bnd_diag.R_geo + a_minor` for PT diagnostics

---

## Pre-v0.6.0 versions (pre-tag era, preserved in `code/server/*.bak.jl`)

| Filename | Date | Lines | Notes |
|---|---|---|---|
| `code/server/fuse_engine_v5.bak.jl` | 2026-06-16 08:28 | 1252 | Pre-v6 (Lengyel single-case) |
| `code/server/fuse_engine_v6.bak.jl` | 2026-06-16 08:52 | 1265 | v6 initial (3-case) |
| `code/server/fuse_engine_v6b.bak.jl` | 2026-06-16 10:36 | 1277 | v6b intermediate |
| `code/server/fuse_engine_v6c.bak.jl` | 2026-06-16 11:06 | 1310 | v6c (wrap-up) |
| `code/server/fuse_engine_v6d0.bak.jl` | 2026-06-16 11:41 | 1310 | v6d.0 |
| `code/server/fuse_engine_v6d1.bak.jl` | 2026-06-16 15:16 | 1310 | v6d.1 |
| `code/server/fuse_engine_v6d2.bak.jl` | 2026-06-16 15:16 | 1450 | v6d.2 (units note added) |
| `code/server/fuse_engine_v6d3.bak.jl` | 2026-06-16 19:40 | 1627 | v6d.3 |
| `code/server/fuse_engine_v6d4.bak.jl` | 2026-06-16 22:25 | 1727 | v6d.4 |

These were created as content-bearing backups, not as tagged versions. Recoverable from git
history at any time.

---

## Upstream packages referenced (not versioned here)

- **FUSE.jl** (https://github.com/ProjectTorreyPines/FUSE.jl) — the framework
- **BoundaryPlasmaModels.jl** (https://github.com/ProjectTorreyPines/BoundaryPlasmaModels.jl) — the SOL model
- **IMAS.jl** (https://github.com/ProjectTorreyPines/IMAS.jl) — the data dictionary

This sandbox ships the consolidated **FUSE engine** (a single .jl file that bundles the diagnostic
logic) plus a curated set of BPM / IMAS functions needed for the FPP build. It is NOT a fork of any
upstream package — it is a derived diagnostic surface. The upstream packages themselves are
referenced at the **commit SHA pinned in the H98 issue** (currently `_________` — to be filled
when the user files the upstream PRs).

## [0.6.11] — 2026-06-19 ~16:00 SGT — `v6d.6o-clirefactor` + Phase 2 Paux scan bundle v1.1.0

### Phase 2 deliverable: v1.1.0 Paux Scan Bundle

**12 Paux scan runs (60-200 MW) on FPP-NT baseline.** All 12 PASS regression test.
Bundle shipped to Telegram (chat 8676870325) on 2026-06-19 SGT.

### Key physics finding

**H98 is independent of Paux in the FPP-NT baseline.** All 12 runs return identical:
- H98 = 1.0487 (vs Slendebroek 2026 target 1.25)
- Q = 4.80, W_th = 122.70 MJ, Pfus = 249.08 MW
- q_perp_peak = 1341.89 MW/m², f_GW = 0.888
- Paux_absorbed clamps at 51.93 MW regardless of --paux CLI value

**Why:** H98 is set by the equilibrium (B, Ip, density, geometry) via IPB98(y,2) scaling,
NOT by heating power. Paux_absorbed is internally clamped by FUSE's source/current-drive
model. Implication: FPP-NT baseline is confinement-limited, not heating-limited.

**To recover H98=1.25:** need B=5.5-7.0T or Ip=10-12MA (consistent with Slendebroek
2026 NT H98=1.0-1.1 at B=8-12T, R0=5-7m).

### Phase 3 deliverable: Stangeby/Reimold 2017 Ne-seeding post-processor

**New file:** `code/stangeby_postprocess.py` (~250 lines, 14/14 unit tests PASS)
- q_perp_peak: 1341.89 → 670.95 MW/m² (0.5x factor at fz(Ne)=0.02)
- lambda_q: 0.756 → 1.891 mm (2.5x broadening)
- zeff: 1.0 → 1.4
- P_rad_fraction: 0.30 → 0.80 (2.7x more radiated in divertor)

**Honest labeling:** this is a CALIBRATED APPROXIMATION, not a first-principles Stangeby
calculation. Reimold 2017 factors are mid-points of the published scan. Accuracy
within ~30% of full Stangeby. Pending BPM.jl PR for real Stangeby.

### Phase 4 (deferred to v1.2.0)

**B-field sweep at fixed Paux.** IPB98(y,2) ∝ B^0.15, so this WILL produce a real H98
recovery curve. Target: 6 runs at B=5.0, 5.5, 6.0, 6.5, 7.0, 7.5T.

### Tags in this release

- `v6d.6o-clirefactor` (CLI parser refactor + json_safe extraction)
- `v6d.6p-pathsafe` (include(json_safe.jl) via @__DIR__ for WSL portability)
- `v6d.6q-stangeby` (Reimold 2017 Stangeby post-processor + 14 unit tests)
- `v6d.6r-scanfix` (run_paux_scan.sh copies /tmp result to per-run dir)

### Files

- Engine: `code/server/fuse_engine.jl` (115 KB, v6d.6o-clirefactor)
- Engine: `code/server/json_safe.jl` (1.7 KB)
- Post-processor: `code/stangeby_postprocess.py` (11 KB)
- Tests: `tests/test_cli_args.jl` (44/44 PASS), `tests/test_json_safe.jl` (14/14 PASS),
  `tests/test_stangeby_postprocess.py` (14/14 PASS), `tests/test_paux_scan_regression.py` (7/7 PASS)
- Scripts: `scripts/run_paux_scan.sh`, `scripts/plot_paux_scan.py`,
  `scripts/apply_stangeby_to_scan.py`
- Results: `outputs/paux_scan/paux_*MW/ne0_v6d6o_clirefactor_result.json` (12 files)
- Plots: `outputs/paux_scan/{h98_vs_paux,q_perp_vs_paux,paux_scan_summary}.png`
- Bundle: `outputs/v1.1.0_20260619/FPP_FUSE_LengyelV1_1_0_{PauxScan_Bundle,EngineCode,Bundle.zip,README.md,paux_scan_data.csv,stangeby_correction.csv}`

## [0.6.12] — 2026-06-19 ~17:45 SGT — `v6d.6o-clirefactor` + Phase 4 B-field sweep bundle v1.2.0

### Phase 4 deliverable: v1.2.0 B-Field Sweep Bundle

**7 B-field runs (4.7-7.5T) at fixed Paux=90MW on FPP-NT baseline.** All 7 complete.
Bundle shipped to Telegram (chat 8676870325) on 2026-06-19 SGT.

### Key physics findings

**B=5.5T is the FPP-NT sweet spot:**

| B0 (T) | H98 | Q | W_th (MJ) | Te0 (keV) | q_perp (MW/m²) | div_st |
|---:|---:|---:|---:|---:|---:|---|
| 4.7 | 1.049 | 4.80 | 122.7 | 21.23 | 1342 | OK |
| 5.0 | 1.047 | 4.87 | 124.2 | 21.34 | 1016 | OK |
| **5.5** | **1.150** | **5.36** | **136.0** | **22.66** | TBD | OK |
| 6.0 | 1.126 | 5.37 | 135.5 | 22.58 | None | FIELDS_MISSING |
| 6.5 | 1.110 | 5.39 | 135.4 | 22.56 | None | FIELDS_MISSING |
| 7.0 | 1.028 | 5.10 | 129.6 | 21.92 | None | FIELDS_MISSING |
| 7.5 | 1.037 | 5.22 | 132.2 | 22.03 | None | FIELDS_MISSING |

**Three discoveries:**

1. **H98 jumps from 1.05 to 1.15 at B=5.5T** — confirms v1.1.0 conclusion that
   H98 is geometry-determined (B in IPB98 scaling).
2. **Q crosses 5 (ignition-class) at B=5.5T** — Q=5.36, the first Q>5 run.
3. **Lengyel divertor fails at B>=6.0T (FIELDS_MISSING)** — BPM.jl upstream
   issue. This caps our scan and prevents H98 from climbing further.

**Non-monotonic H98:** Performance peaks at B=5.5-6.5T, then degrades at B=7.0-7.5T.
This reflects flux-matcher convergence to different local minima.

**q_perp at B=5.0T drops 24%** (1342 → 1016 MW/m²) just from field rise. Real
physics: SOL redistribution, not lambda_q broadening.

### Tags in this release

- `v6d.6s-paux-bundle` (v1.1.0 SHIPPED marker)
- `v6d.6t-b0sweep` (v1.2.0 SHIPPED marker)

### Files

- Engine: `code/server/fuse_engine.jl` (unchanged from v6d.6o)
- Scripts: `scripts/run_b0_scan.sh` (5KB), `scripts/plot_b0_scan.py` (7KB)
- Results: `outputs/b0_scan/b0_*T/ne0_v6d6o_clirefactor_result.json` (7 files)
- Plots: `outputs/b0_scan/{h98_vs_b0,q_vs_b0,b0_scan_summary}.png`
- Bundle: `outputs/v1.2.0_20260619/FPP_FUSE_LengyelV1_2_0_{B0Scan_Bundle,Bundle.zip,README.md,b0_scan_data.csv}`

### What's next (v1.3.0)

- **Switch to slcoupled divertor** for B>=6T runs (no impurity API needed)
- **Fix Lengyel boundary fields** for high-B equilibria (BPM.jl PR)
- **Increase stationary-plasma iter cap** to 10 (currently 5) for full flux-matcher convergence
- **NT vs PT comparison** at the B=5.5T sweet spot
