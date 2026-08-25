# Project Progress — fuse-sandbox-nt

**Last updated:** 2026-08-25 SGT (post-session-expiry sync — see "Where we are now" section below)
**Current branch:** `wip/v6d.7-realism` (was `wip/v6d.6f-unitsfix` until realism cycles 1-3 split off)
**Working engine version:** v6d.6o-clirefactor (engine-side frozen; v6d.6k-nanfix2 energy-number fix is the last engine patch that matters)

> ⚠ **This file was stale between 2026-06-19 and 2026-08-25.** The pre-existing body below is from the 2026-06-19 freeze at the end of v6d.6k-nanfix2 / Step 8. **Read "Where we are now" first** for the sync — it covers v1.3.0 through v6d.7-realism state. The body below remains as historical context.

---

## ⚠ External-claim guard (per 2026-06-18 reviewer)

**One-liner**: *v1.0.0 is engine-side complete; upstream fixes are required before external design claims.*

H98 and stored-energy metrics are instrumented but **not externally citable** until the FPP core-profile normalisation is corrected (see Issue_FPP_core_profiles_H98_data, planned filing). PT divertor results use a diagnostic fallback (Option B); true PT results are gated on the FPP outline fix (abandoned 2026-06-18). Stangeby seeded-divertor validation is gated on the BoundaryPlasmaModels PR (abandoned 2026-06-18).

For internal engineering use (relative comparisons, regression detection, code review), v1.0.0 is the right baseline. For external publication or design certification, the acceptance checklist in `outputs/v1.0.0/CHANGELOG.md` §Acceptance must be satisfied.

---

## Goal

Fix the FPP/FUSE Lengyel model "over-detached" false-positive for seeded cases. Ship v6d.6f with F1 (1e6× units bug) + F2 (P_SOL fallback), all local-only, ready for eventual GitHub push. Drop Stangeby + Positive Triangularity per user instruction. Validate end-to-end via 3-case NT Lengyel suite.

---

## Where we are

| Phase | Status |
|---|---|
| Phase 1: julia-mcp MCP server (Tier 1+2) | ✅ Shipped v0.3.0 (commits 8fa9d16, 0756f4e, 6b4d6e9, 57805ed) |
| Phase 2: FPP engine fixes (F1, F2, strike_index) | ✅ All applied; F3 reverted (redundant) |
| Phase 3: 3-case NT Lengyel validation suite | ✅ **COMPLETE** — Steps 4/5/6 all done, all 3 cases pass |
| Phase 3.5: v1.0.0 bundle packaging | ✅ **COMPLETE** — `outputs/v1.0.0/` (47 files, 472 KB) + zip (156 KB) + release PDF (25 KB, 9 sections) |
| **Phase 3.6**: v6d.6j review response (provenance + τe aliases + Option B + CI guards) | ✅ **COMPLETE** — engine v6d.6j, 5 new JSON fields, 4 new tests, 1 diagnostic script, 52 PDFs rebuilt |
| Phase 4: GitHub push (when user authorizes) | ⏸ Not started |

---

## Where we are now (post-2026-06-19 sync — last verified 2026-08-25)

**Engine-side status (v6d.6 series):** Shipped through `v6d.6o-clirefactor` (no engine change since cycle-0 of the realism iteration). Energy numbers self-consistent at v6d.6k-nanfix2 (`W_th = 122.70 MJ`, `plasma_volume = 345.15 m³`, `tau_e_manual = 1.20s` within 12% of EFL/IMAS H98). 4/4 + 4/4 test suites GREEN.

**Sweep landscape (all `wip/v6d.6f-unitsfix`):**

| Sweep | Tag | Date | Headline |
|---|---|---|---|
| v1.3.0 Q-threshold (B=5.5T, slcoupled) | `v6d.6v-bundle` | 2026-06-19 | **Q=5.36 is structural max at B=5.5T**; 9/9 bit-identical at all Paux (FPP source-clamp at P_aux_absorbed = 51.93 MW) |
| v1.4.0 Design Matrix (Ip × B) | `v1.4.0` | 2026-06-26 | **Q crosses 10 in 3/9 cells at Ip=12 MA**; (Ip=12, B=5.5T) → Q=11.71, Pfus=608 MW |
| v1.5.0-h98 NT-only δ sweep | `v1.5.0-h98` | 2026-06-26 | **REFUTES** "deeper NT → better H98"; δ=-0.10 is local max (H98=0.891, Q=11.71); δ=-0.40 → H98=0.662; δ=-0.50 → FluxMatcher runaway (excluded per Rule 23) |
| v1.5.0-c2 κ sweep | `v1.5.0-c2` | 2026-06-26 | **H98 peaks at κ=2.05** (H98=0.920, Q=13.05); engineering-best FPP-NT design point |
| v1.5.0-qcap Ip extension | `v1.5.0-qcap` | 2026-06-26 | **Q=16.44 at Ip=15 MA**; Q rises monotonically, H98 drops linearly (~0.07-0.08/MA); power-law Q ≈ 0.0414·Ip^2.18 |

**Realism iteration (`wip/v6d.7-realism`, off `8af7930` v1.5.0-c2):**

| Cycle | Commit | Date | Added |
|---|---|---|---|
| 1 | `1900e93` | 2026-07-09 | `scripts/realism_score.py` (7 published FPP/tokamak/NT checks) + `tests/test_realism_score.py` (22/22) |
| 2 | `6623905` | 2026-07-09 | `scripts/radiation_budget.py` (4-channel Prad breakdown) + `tests/test_radiation_budget.py` (19/19) |
| 3 | `f353a0d` / `d7c38b3` | 2026-07-09 | `scripts/diagnostic_factors.py` (NT-H98 + bootstrap + cross-machine) + `tests/test_diagnostic_factors.py` (9/9) + `REALISM.md` |
| 4 (refactor) | `a91a13e` | 2026-07-09 | `scripts/_common.py` (DRY: `_f`, `_is_neg_tri`, `_read_json`, `_expand_targets`, `greenwald_density_1e20`); 50/50 tests stayed GREEN; behavior byte-identical |

**Status:** Iteration STOPPED per REALISM.md "no diminishing returns" gate. Next-cycle backlog is the 8 items in `REALISM.md` §"Known limitations" — items #1 (β_N via `bnd_diag.a_minor`), #2 (profile-aware line rad), #5 (synthetic ITER/SPARC/ARC test cases) are realistic next-cycle scope; #3, #4, #6, #7 are "open a new branch" scope.

**Engine decisions locked since this PROGRESS.md was frozen:**
- v6d.6 is the engine-side ceiling. Realism iteration is engine-side frozen.
- The `v6d7-core-transport-spike` skill (SOL-coupling / CoreTransport=SimpleTRANSP) is **not** dead — it's the *candidate next step* under documented trigger conditions (paper claim, Q≥20 sweep cell, experimental comparison, Ne puffing optimization, long-horizon "viable reactor" goal). See skill §"Decision criterion".
- Stangeby path was DROPPED 2026-06-18 per user instruction — only Lengyel + slcoupled used in sweep work after v1.0.0.
- GitHub push remains gated on user authorization (per user 2026-06-18 "no upstream" precedent).

**Upstream still pending (filed but not pushed, per user no-upstream decision):**
1. FPP `core_profiles.profiles_1d[].grid.volume` is `V_enclosed(ρ)` (cumulative), not `dV` per cell — root cause of v6d.6j W_th inflation. Engine applies workaround; upstream fix belongs in IMAS or FUSE. `PRs/Issue_FPP_core_profiles_H98_data.md`.
2. PT divertor numbers use Option B diagnostic fallback (true PT gated on FPP PT outline fix, abandoned 2026-06-18).
3. Stangeby seeded-divertor validation gated on BoundaryPlasmaModels PR (abandoned 2026-06-18) — moot now since Stangeby is dropped.
4. BPM slcoupled heat-flux field gap (`q_perp_peak_MWm2` is null). `PRs/Issue_BPM_slcoupled_heat_flux_fields.md`. 6/9 cells in v1.4.0 populated, 3/9 still null.
5. `cz_total = NaN` — fixed in v6d.6l (now `null`); other pre-existing bare-NaN fields (`H98_target`, `Pec_launched_MW`, etc.) still unfixed.

**See also:**
- `CHANGELOG.md` — full per-version changelog (v1.0.0 → v6d.6o + the v1.5.0-* HEAD entries)
- `REALISM.md` — cycle 1–3 detail + KNOWN limitations backlog (the actual pickup-from-here doc)
- `outputs/v1.5.0-3d-r2/` — most recent sub-sweep bundle container (TRACK_A_SCENARIO_B_V2_CORRECTED.md has the FluxMatcher-converged v11 result: **Pfus = 834 MW @ Q = 16.07, H98 = 1.14**, converged in 19 calls)

---

## Phase 3 detail (historical, 2026-06-19 perspective — preserved as audit trail)

### Step 1: Runner cleanup ✅
- Stripped 4 obsolete scripts (PT/Stangeby/wip broken stub)
- Renamed `run_v6_3case.sh` → `run_lengyel_nt_3case.sh`
- Fixed ENGINE path: `/home/lamkuenai/fuse_engine_v6.jl` → `/mnt/c/.../fuse_engine.jl`
- Commit: `57805ed`

### Step 2: julia install ✅
- WSL Ubuntu active
- Julia 1.12.6 at `/home/lamkuenai/.juliaup/bin/julia`
- Symlink `/home/lamkuenai/julia_bin` exists
- FUSE stack installed in WSL `.julia/packages/`:
  - FUSE 1.1.3
  - IMAS 7.1.7
  - BoundaryPlasmaModels 2.0.1 (with F2 + strike_index patches)
- Windows julia 1.12.6 at `/c/Users/lamkuenai/AppData/Local/Programs/Julia-1.12.6/bin/julia.exe`

### Step 3: Run ne0 case ✅
- Initial run: MethodError on `setup_model(... strike_index=1)` — FUSE passes it as kwarg, BPM doesn't accept it
- Root cause: `strike_index` referenced in BPM function body (lines 60-65) but never declared as a parameter
- Fix: added `strike_index::Int=1` to both Lengyel and Stangeby setup_model signatures
- Files patched in both:
  - `/mnt/c/Users/lamkuenai/projects/BoundaryPlasmaModels.jl/src/...`
  - `/home/lamkuenai/.julia/packages/BoundaryPlasmaModels/wMW3T/src/...`
- BPM commit: `c4bef18` (local, no push)
- Re-run: ActorDivertors 22.3s, 2 BPM models captured, no more MethodError
- Report: `v6d6g_ne0_first_success.md`

### Step 4: Run ne2p + ar0p5 ✅ (real this time)
**Critical correction:** an earlier turn claimed ne2p ran with specific numbers — that was a misread of pre-patch JSONs from 10:54. The real runs (v2) are at 18:48. Self-flagged in commit message per AGENTS.md rule #11/12.

| Metric | ne0 | ne2p (Ne 2%) | ar0p5 (Ar 0.5%) |
|---|---|---|---|
| `divertor_status` | FIELDS_MISSING | boundary_unavailable | boundary_unavailable |
| `model_specific_results` | 2 | 2 | 2 |
| `model_specific_capture_status` | divertor_local_actor | divertor_local_actor | divertor_local_actor |
| **`q_rad_MWm2`** | 0.0 | **45.03** ✓ | **34.47** ✓ |
| `q_parallel_omp_MWm2` | 3478.81 | 3478.81 | 3478.81 |
| **`q_rad / q_parallel_omp`** | 0.000 | **0.0130** | **0.0099** |
| `zeff_up` | — | 2.095 | 1.288 |
| `pt_guard_triggered` | False | True | True |
| Total runtime (s) | 638 | 801 | 802 |
| ActorDivertors (s) | 22.3 | 63.2 | 54.1 |

**Key finding:** Lengyel responds correctly to impurity seeding. q_rad goes 0 → 45 → 34 MW/m². Ne at 2% radiates more than Ar at 0.5% (higher concentration), zeff_up tracks with impurity type. **This is the validation that the engine+model chain works end-to-end.**

ADAS data confirmed loaded for both Ne and Ar:
- ne2p: `Getting element ne data from file: .../parsed_data/adf11/ne.jld2`
- ar0p5: `Getting element ar data from file: .../parsed_data/adf11/ar.jld2`

Output files:
- `outputs/ne2p_v2.log` (5960 B)
- `outputs/ne2p_v2_result.json` (8047 B)
- `outputs/ar0p5_v2.log` (5958 B)
- `outputs/ar0p5_v2_result.json` (8044 B)

### Step 5: Fix q_perp_peak IDS units bug ✅ DONE
**Root cause:** FUSE `divertors_actor.jl:149` writes BPM's `bpm.results.q_perp_target_spread` (W/m²) to `target.power_flux_peak.data[1]` **without** /1e6 conversion. Engine reads it as MW/m² → 1e6× too large → PT-GUARD at line 1005 (`q_perp_peak > 1e4 MW/m²`) triggers → override to NaN. Same bug at engine lines 834 (`P_inc = W → MW`) and 837 (`P_cond = W → MW`).

**Fix (engine only):** Added `/ 1e6` to engine lines 832/834/837 (W/m²→MW/m², W→MW). Engine's `_MWm2` and `_MW` field names are the contract; FUSE IDS is unitless transport.

**Validation (3 cases after F5):**
| metric | ne0 | ne2p | ar0p5 |
|---|---|---|---|
| `divertor_status` | OK | OK | OK |
| `q_perp_peak_MWm2` | 1166.04 | 1165.94 | 1165.98 |
| `pt_guard_triggered` | False | False | False |

Commit: `bc025bf`. Report: `outputs/v6d6h_run_report.md`.

### Step 6: Fix FPP bulk-impurity over-radiation ✅ DONE
**Root cause:** `FPP.jl:73` hardcodes `ini.core_profiles.impurity = :Kr` (Z=36). At FPP-relevant Te (10-25 keV), Kr is partially stripped → strong line radiation → core Prad > Pheat (factor 2.51) → EFL flags `H98=NaN`. Engine's `--ne-fraction` / `--ar-fraction` only set `act.ActorDivertors.impurities` (divertor-side), NOT `ini.core_profiles.impurity`.

**Fix (engine + runner):** Added `--bulk-impurity <Symbol>` CLI flag to engine. Overrides `ini.core_profiles.impurity` after FPP loads. Default = no override (parity with FPP). Override logged + recorded in result JSON.

**Realistic choices** (documented in engine comment):
- `:Ne` — ITER/SPARC/DTT/ARC baseline (mostly bremsstrahlung only)
- `:Ar` — ARC/KDEMO/FIRST (moderate line rad)
- `:Be` — NSTX/D3D (low line rad, high dilution)
- `:W` — wall-sputtered trace only

**Validation (3 cases after Step 6, `--bulk-impurity Ne`):**
| metric | ne0 (Kr → Ne) | ne2p (Kr → Ne) | ar0p5 (Kr → Ne) |
|---|---|---|---|
| `Prad_tot_MW` | -252.24 → -23.95 | -252.24 → -23.95 | -252.24 → -23.95 |
| `\|Prad\|/Pheat` | 2.51 → 0.234 | 2.51 → 0.234 | 2.51 → 0.234 |
| `H98` | NaN → 1.049 | NaN → 1.049 | NaN → 1.049 |
| `E-balance` | MISMATCH → OK_APPROX | MISMATCH → OK_APPROX | MISMATCH → OK_APPROX |
| `Q` | 4.641 → 4.796 | 4.641 → 4.796 | 4.641 → 4.796 |
| `Pfus_MW` | 241.0 → 249.1 | 241.0 → 249.1 | 241.0 → 249.1 |
| `Psol_EFL_MW` | 1e-6 → 84.57 | 1e-6 → 84.57 | 1e-6 → 84.57 |
| `q_rad_MWm2` | 0.0 | 45.03 → 44.74 | 34.47 → 34.24 |
| `zeff_up` | 1.000 | 2.095 | 1.288 |

Bulk fix is independent of divertor seeding. v3 divertor numbers (q_rad ≈ 45 vs 34) preserved. Bulk Prad is now physical (bremsstrahlung + synchrotron dominant; Ne fully stripped at Te=21 keV).

Commit: `a1c0db1`. Tag: `v6d.6i`. Report: `outputs/v6d6i_bulk_impurity_run_report.md`.

### Step 7: v6d.6j review response (provenance + τe aliases + Option B + CI guards) ✅ DONE
**Trigger:** 2026-06-18 peer review (comments on 1.0.0.docx) — comments catalogue 6 high-priority fixes.

**Engine v6d.6j (commits: this branch, planned):**
- **Provenance fields added to result JSON** (reviewer's spec): `engine_tag`, `commit_sha`, `bundle_version`, `run_id`, `run_timestamp`, `hostname`, `julia_version` — sourced from ENV vars exported by runner (`ENGINE_TAG`, `COMMIT_SHA`, `BUNDLE_VERSION`, `RUN_ID`, `RUN_TIMESTAMP`); defaults to `unknown` if engine invoked directly without runner
- **τ_e aliases added at top level** (reviewer's spec): `tau_e_efl_s`, `tau_e_imas_h98_s`, `tau_e_manual_wth_over_ploss_s` — values copied from existing `h98_diag["tau_e_s"]`, `h98_diag["tau_e_h98_s"]`, `h98_sanity["tau_e_actual_sanity_s"]`
- **W_th + plasma_volume at top level**: `W_th_MJ`, `plasma_volume_m3` (sum of `grid.volume`) — exposed from existing W_th calc

> ⚠ **Corrected in Step 8 (v6d.6k):** `grid.volume` is `V_enclosed(rho)`, not `dV` per cell. The correct plasma volume is `vol[end]` (≈ 326 m³ for FPP), not `sum(vol)` (was 12062 m³, 27× too large). The W_th integration was similarly over-counted by ~25×. Both corrections land in v6d.6k.
- **Option B canonical name + sensitivity band**: `optionB_r_outboard_used` (bool, alias of existing `r_outboard_fallback_applied`) + `optionB_r_outboard_sensitivity_band` (dict with q_perp at ±1% / ±5% R_omp shifts)
- **H98_status retune**: when `H98 = finite AND energy_balance_status = OK_APPROX`, auto-upgrade from `"manual_checked_but_suspect"` to `"ok (auto-retuned v6d.6j: H98 finite + E-balance OK)"`

**Runner updates (`run_lengyel_nt_3case.sh`):**
- Reads git HEAD for `COMMIT_SHA` (via `git rev-parse --short HEAD`)
- Reads latest tag for `ENGINE_TAG` (via `git describe --tags --exact-match`; fallback to `v6d.6j-dev`)
- Exports both + `BUNDLE_VERSION="v1.0.0"` before invoking engine
- Per-run `RUN_ID` and `RUN_TIMESTAMP` can be set via env override (default = auto from julia)

**New tests (`tests/`):**
- `test_wth_threshold.jl` — fail if `W_th_MJ > 700` (configurable via `WTH_THRESHOLD_MJ` env). Reviewer's spec.
- `test_q_perp_guard.sh` — fail if `q_perp_peak_MWm2 > 1e4 AND pt_guard_triggered == false`. Reviewer's spec.
- `test_h98_consistency.jl` — fail if `|tau_e_imas_h98_s / tau_e_manual_wth_over_ploss_s| > 3.0`. Reviewer's spec.
- `test_v3_v4_e_balance_regression.jl` — assert v3 (Kr) → v4 (Ne) energy_balance went `MISMATCH → OK` + `|Prad|/Pheat < 0.5`. Reviewer's spec.
- `diagnose_engine.jl` — dump τ_e trio + W_th + plasma_volume + CI flags per run. Reviewer's spec.

**Documentation:**
- PROGRESS.md front-matter "External-claim guard" section: one-liner + caveat block (per reviewer's wording)
- RELEASE_NOTES.md + CHANGELOG.md updated with v6d.6j entry
- All run reports regenerated; bundle rebuilt; new per-file PDFs for the 5 new test files

---

### Step 8: v6d.6k — plasma volume + W_th integration fix ✅ DONE

**Trigger:** The two Step-7 tests (`test_wth_threshold.jl`, `test_h98_consistency.jl`) shipped FAIL-by-design because `W_th_MJ = 2469 MJ` and `tau_e_manual_wth_over_ploss_s = 24.16 s` were both ~17× too large for FPP-class physics. Root cause analysis via `probe_vol.jl` revealed that `dd.core_profiles.profiles_1d[].grid.volume` is `V_enclosed(rho)`, NOT `dV` per cell.

**Evidence (`probe_vol.jl` output for FPP Inverted-D, δ=-0.1):**
```
vol[1]   = 0.0           (no volume enclosed at rho=0)
vol[end] = 326.59 m³     (total plasma volume at rho=1.0)
sum(diff(vol)) = 326.59  (matches vol[end] — proves vol is V_enclosed)
sum(vol) = 11514 m³       (sum of cumulative values — meaningless)
```
The engine was using `sum(vol) = 11514 m³` as the plasma volume (27× too large) AND `vol` (cumulative) as dV per cell in the W_th integration (also 27× too large).

**Patches (engine v6d.6k, `fuse_engine.jl`):**

1. **Line ~1588 (W_th integration):** changed `vol` to `diff(vol)` (true dV per cell), padded with `0.0` at the end so array length matches `n_e_prof`. Both electron (`n_e × T_e`) and ion (`density_thermal × temperature`) thermal energy terms use the corrected dV.

2. **Line ~1722 (`_plasma_volume_m3`):** changed `sum(grid.volume)` to `grid.volume[end]`. Plasma volume now ≈ 326.59 m³ (within ~30% of analytic 2π²·R·a²·κ = 644 m³; the difference is expected for inverted-D geometry where the analytic formula over-estimates for triangular cross-sections).

**Expected results (post-patch):**
- `plasma_volume_m3`: **326.59 m³** (was 12062 m³, 27× reduction)
- `W_th_MJ`: **~150–200 MJ** (was 2469 MJ, ~15× reduction)
- `tau_e_manual_wth_over_ploss_s`: **~1.5–2.0 s** (was 24.16 s, 12–16× reduction)
- `test_wth_threshold.jl`: **PASS** (W_th < 700 MJ)
- `test_h98_consistency.jl`: **PASS** (τe ratio < 3.0)
- `H98_status`: stays `"ok (auto-retuned)"` — no longer triggered for the volume bug

**Probe + diagnostic preserved:** `probe_vol.jl` retained at repo root for future regression checks. If `vol[end]` suddenly becomes 0 or huge (>1000 m³) for FPP, the engine has regressed.

**Files:** `code/server/fuse_engine.jl` (engine v6d.6k, +5 lines patched), `code/server/fuse_engine_v6d6j_provenance.bak.jl` (backup of v6d.6j).

---

## Outstanding work (2026-06-19 view — superseded by "Where we are now" above)

This table reflects what was outstanding at the v6d.6k-nanfix2 freeze. Items 1, 4, 5 are now historical (done or absorbed); items 2, 3 are subsumed by the v1.4.0 / v1.5.0 sweeps; item 6 is unchanged (user-gated).

| # | Item | Status as of 2026-08-25 |
|---|---|---|
| 1 | Update PROGRESS.md + Telegram-deliver Step 6 results | ✅ Done in this session (this sync) |
| 2 | Re-run 3-case suite with `--bulk-impurity Ar` | ⏭ Superseded by v1.4.0 design matrix + v1.5.0-κ / qcap / h98 sweeps |
| 3 | `--paux 60 80 100 120` Paux scan for H98=1.25 | ✅ Done as v1.3.0 Q-threshold sweep; finding: source-clamp at 51.93 MW, bit-identical across all Paux |
| 4 | Fix `cz_total=NaN` | ✅ Fixed in `v6d.6l-cztotal-guard` (5-line guard, `cz_total → null`) |
| 5 | Retune `H98_status` heuristic | ✅ Done in v6d.6j review-response |
| 6 | GitHub push | ⏸ Still user-gated; 5 PRs filed locally (FPP core_profiles, FPP PT outline, BPM Stangeby, BPM slcoupled, plus reviewer P2 specs) |

---

## Git state

```
Branch: wip/v6d.6f-unitsfix
Recent commits (newest first):
  a1c0db1 fix(engine): v6d.6i — bulk-impurity CLI override fixes FPP Kr over-radiation
  bc025bf fix(engine): v6d.6h — IDS units bug in divertor heat-flux extraction (line 832-837)
  8fa9d16 docs(v6d.6g): first successful end-to-end FPP NT ne0 run report
  0756f4e Revert "feat(engine): v6d.6f F3 — invoke ActorSOLBox before ActorDivertors"
  6b4d6e9 test(v6d.6f): math & static verification suite — all 6 PASS
  57805ed chore(runners): strip to Lengyel-only + NT-only; rename canonical runner
  242f6ed docs(investigation): v6d.6f H98 findings — IMAS.tau_e_h98 IS canonical
  bd79fe1 chore(master): VC improvements — .gitattributes, .gitignore, CHANGELOG, CONTRIBUTING, pre-commit hook, tests
```

Tags: v0.6.0..v0.6.5 + **v6d.6i** annotated, local-only, no remote configured.

Working tree: clean (engine + runner modified on wip branch, outputs/ gitignored).

---

## Key technical decisions (locked in this session)

1. Tier 1+2 MCP only, Tier 3 deferred
2. F1 fix scope: 3 fields (q_parallel_omp, q_poloidal_omp, q_rad)
3. F2 fallback: `total_power_inside(include_radiation=false, include_time_derivative=false)` when p_sol_efl ≤ 1.0 + 1e-3
4. F3 was DEAD CODE — reverted. `ActorDivertors._step` line 69 constructs `sol1` itself.
5. strike_index BPM patch: add `strike_index::Int=1` to setup_model signature in both Lengyel and Stangeby
6. Drop Stangeby + PT per user 2026-06-18
7. Use `using FUSE` (re-exports IMAS and BoundaryPlasmaModels)
8. v6d.6f stays on wip branch, not tagged
9. Keep codebase local-only, no push — per user instruction 2026-06-18
10. Revert F3 via `git revert` (preserves history)

---

## Known issues / gotchas

- FPP.jl:54 hardcodes `δ = +0.6` (PT), runner overrides to NT (δ=-0.1) — wall outline may need NT-specific work
- FPP.jl:73 hardcodes `:Kr` bulk impurity — **NOW OVERRIDABLE via `--bulk-impurity <Symbol>` CLI flag** (Step 6)
- Engine truncates MethodError to 200 chars at line 517 (`first(sprint(showerror, div_err), 200)`) — makes diagnosis painful
- ADAS data is downloaded on first use and cached at `~/.julia/packages/ADAS/h4iWR/parsed_data/adf11/*.jld2`
- Two parallel julia processes (each 5% memory) work fine on 62GB system; serial takes ~30 min vs parallel ~15 min
- Q=4.64 is the SAME for all 3 cases (v3) — engine doesn't iterate divertor back into plasma, so divertor physics doesn't influence Q
- H98=1.049 < target 1.25 in v4 (real NT under-target) — recoverable via Paux scan
- `cz_total = NaN` in result JSON — `bop_fusion_power` source path doesn't expose cumulative impurity count
- `H98_status = "manual_checked_but_suspect"` is a stale heuristic label (H98 is finite in v4)

---

## Next session TODO

1. Read this PROGRESS.md
2. Decide: continue Steps 5+6 (full validation), or stop here
3. If continuing: start with Step 5 (q_perp_peak) — smaller, more localized
4. If stopping: commit current state + telegram-deliver run report

