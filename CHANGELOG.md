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
- **F3 — `ActorSOLBox` invocation in sandbox engine** (file: `code/server/fuse_engine.jl`
  new block at line ~489). The FPP build does NOT run `ActorSOLBox` by default; without it,
  `ActorDivertors` fails with `MethodError: no method matching setup_model(::LengyelModel, ...)`
  because BPM.setup_model expects `sol1::IMAS.OpenFieldLine` (5th positional arg) which
  `ActorSOLBox` populates. v6d.6f adds an explicit `FUSE.ActorSOLBox(dd, act)` call right before
  `FUSE.ActorDivertors(dd, act)`, wrapped in its own try/catch so a SOL failure doesn't poison
  the rest of the chain. **This is the F3 fix from review-7 that unblocks F1+F2 validation.**

### Known NOT fixed
- **F4 — re-validation of the full 3-case Lengyel suite with F1+F2+F3 in place.**
  F1+F2+F3 patches are now in source but not yet validated end-to-end.
  The next step is to re-run the 3-case suite (ne0 / ne2p / ar0p5) and confirm
  q_rad, q_parallel_omp, q_perp_target, zeff_up are physically meaningful
  (no NaN, no 1e6× errors, no 1W placeholders).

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
