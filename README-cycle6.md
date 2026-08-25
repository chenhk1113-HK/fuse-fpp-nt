# README-cycle6.md — FUSE FPP-NT Cycle-6 Index

**Date:** 2026-08-25 SGT (cycle-6 ship + cycle-7 addendum + cycle-8 addendum)
**Project:** FUSE FPP-NT (negative-triangularity tokamak simulation)
**Standing version:** `wip/v6d.7-realism` @ commit `b343798` (cycle-6) → cycle-7 addendum → cycle-8 addendum (this version)
**Engine:** v6d.6o-clirefactor (md5 `7156dc72...`, untouched through cycle-6 + cycle-7 + cycle-8)
**Test totals:** **40 tests** across 3 files (11 + 12 + 17) — see §"Test inventory" below.

This README is the cycle-6 deliverable index per the **fuse10.docx** reviewer audit (Tier 3 items T3-1, T3-2, T3-3 — closed by this single doc).

---

## 📁 File index (cycle-6-relevant files)

### Narrative documents (start here for review)

| File | What's in it |
|---|---|
| [`README.md`](README.md) | Top-level project README (pre-cycle-6; for chronology) |
| [`PROGRESS.md`](PROGRESS.md) | Session-by-session progress log; post-2026-06-19 sync on top |
| [`CHANGELOG.md`](CHANGELOG.md) | Per-version change log (v1.0.0 → v6d.6o + v1.5.0-* releases) |
| [`RELEASE_NOTES.md`](RELEASE_NOTES.md) | Engine-side complete; upstream fixes required |
| [`REALISM.md`](REALISM.md) | Cycle-1/2/3 authoritative detail + 8-item KNOWN-limitations backlog |
| [`outputs/CYCLE-6-WRITEUP.md`](outputs/CYCLE-6-WRITEUP.md) | Cycle-6 cross-pollination writeup (this session's headline) |
| **`README-cycle6.md` (this file)** | Cycle-6/7 deliverable index + CLI workflow + test inventory |

### Working code (scripts/)

| File | Purpose | Cycle |
|---|---|---|
| [`scripts/_common.py`](scripts/_common.py) | Shared field/path/CSV/Greenwald helpers | 4 (DRY refactor) |
| [`scripts/realism_score.py`](scripts/realism_score.py) | Per-JSON realism audit (7 published physics limits; 3 strictness levels) | 1 |
| [`scripts/radiation_budget.py`](scripts/radiation_budget.py) | Per-JSON radiation breakdown (brem/sync/line/CX channels) | 2 |
| [`scripts/diagnostic_factors.py`](scripts/diagnostic_factors.py) | NT-H98 correction + bootstrap + cross-machine + Brown 2026 dipole channel | 3 + 5 + 6 |
| [`scripts/_kalpha_prototype.py`](scripts/_kalpha_prototype.py) | Pre-cycle-6 prototype (used to validate `kalpha_from_tau_e`) | 6 prototype |
| [`scripts/_mnemosyne_update.py`](scripts/_mnemosyne_update.py) | One-shot Mnemosyne updater for Brown 2026 | 5 |
| [`scripts/_mnemosyne_update_cycle6.py`](scripts/_mnemosyne_update_cycle6.py) | Cycle-6 verdict memory updater | 6 |
| **`scripts/run_all_realism_tests.sh`** *(cycle-7 addendum)* | Single regression gate (runs all 3 test files) | 7 |

### Test suites (tests/)

| File | Coverage | # tests |
|---|---|---|
| [`tests/test_realism_score.py`](tests/test_realism_score.py) | Cycle-1 realism_score | 10 |
| [`tests/test_radiation_budget.py`](tests/test_radiation_budget.py) | Cycle-2 radiation_budget | 11 |
| [`tests/test_diagnostic_factors.py`](tests/test_diagnostic_factors.py) | Cycle-3 + 5 + 6 + 7 addendum | 16 |

### Engine (NOT included in this index; see engine backup chain separately)

- `code/server/fuse_engine.jl` (116 KB) — engine unchanged at v6d.6o-clirefactor.
- Backup chain: `fuse_engine_v6d6{e,h,i,j_provenance,k_nanfix2,l_cztotal_guard,m_jsonsafe,o_clirefactor}.bak.jl` — see commit messages for what each backup preserved.

---

## 🚀 End-to-end CLI workflow (cycle-6 from a fresh clone)

**Prerequisites:** Python 3.14+ (uses `C:\Python314\python.exe` per Device Guard workaround; hermes-agent venv blocked). NO new dependencies — pure stdlib.

### Step 1 — Run the engine (pre-condition for steps 2-3)
```bash
# Engine is unchanged; just run the existing pipeline on FPP-NT
cd /c/Users/lamkuenai/projects/fuse-sandbox-nt/code/server
julia fuse_engine.jl --case fpp_nt --b0 4.7 --ip 8.0 --ne-fraction 0.02 --bulk-impurity Ne
# Output: outputs/<run-name>_result.json (e.g., ne0_v6d6k_nanfix2_result.json)
```

### Step 2 — Cycle-1 realism audit
```bash
cd /c/Users/lamkuenai/projects/fuse-sandbox-nt
python scripts/realism_score.py outputs/ne0_v6d6k_nanfix2_result.json
# Output: 7 PASS/FAIL/WARN verdicts per JSON + verdict summary
python scripts/realism_score.py --csv outputs/v150_3d_r2/  # batch over a directory
python scripts/realism_score.py --strictness strict    # design-cert threshold
```

### Step 3 — Cycle-2 radiation budget breakdown
```bash
python scripts/radiation_budget.py outputs/ne0_v6d6k_nanfix2_result.json
# Output: 4 channels (brems, sync, line, CX) summed and compared to Prad_tot_MW
python scripts/radiation_budget.py --csv outputs/v150_3d_r2/
```

### Step 4 — Cycle-3 + 6 diagnostic factors (NT-H98, bootstrap, cross-machine, dipole)
```bash
python scripts/diagnostic_factors.py outputs/ne0_v6d6k_nanfix2_result.json
# Output: NT-H98 correction, beta_p, f_bootstrap, cross-machine table
```

### Step 5 — Cycle-6 cross-pollination channels (this session's deliverable)

The cycle-6 addendum ships 4 new CLI flags. **None of them re-run the engine**; they consume the JSON from step 1.

```bash
# Place 2: tau_e framework — Bohm vs gyro-Bohm regime for FPP-NT
python scripts/diagnostic_factors.py --kalpha-both outputs/ne0_v6d6k_nanfix2_result.json
# Output: rho*, k_alpha Bohm, k_alpha gyro-Bohm, ratio k_3/k_2 (must == rho*)

# Place 1: H98-as-H-factor cross-check (FPP-NT vs dipole benchmark)
python scripts/diagnostic_factors.py --kalpha-vs-dipole outputs/ne0_v6d6k_nanfix2_result.json
# Output: FPP/dipole ratio; honors structural-validation caveat

# Cross-machine reference table with dipole rows (Brown 2026 Reactor A & B)
python scripts/diagnostic_factors.py --cross-machine --include-dipole
python scripts/diagnostic_factors.py --cross-machine --include-dipole --csv

# Q_sci sanity check + wall-loading comparison
python scripts/diagnostic_factors.py --dipole-q-check
python scripts/diagnostic_factors.py --dipole-wall-loading

# Place 3: Slendebroek-style regression — synthetic dipole + realism_score
python scripts/diagnostic_factors.py --dipole-residual
# Output: WARNING banner + verdict table for Reactor A + Reactor B
```

### Step 6 — Verify nothing regressed (single regression gate)
```bash
./scripts/run_all_realism_tests.sh
# Output: 40 passing (11 + 12 + 17), exit 0 on green
```

### Step 6b — Cycle-8 addendum: CLI sensitivity sweeps
```bash
# T1-3: edge-volume fraction sweep for line radiation at high Te_core
python scripts/radiation_budget.py --edge-volume-fraction 0.10 outputs/*.json
python scripts/radiation_budget.py --edge-volume-fraction 0.50 outputs/*.json
# The chosen value appears in the text-report header and the CSV
# `edge_volume_fraction_used` column for audit trail.

# T1-4: detect thermal-only β_N proxy programmatically
python -c "
import json, scripts.realism_score as rs
d = json.load(open('outputs/ne0_v6d6k_nanfix2_result.json'))
res = rs.score_one(d, rs.PROFILES['default'])
print(res['proxy_warnings'])  # [{'check': 'beta_n_no_wall', 'marker': 'PROXY', 'value': ...}]
"
# Downstream parsers can read `res['proxy_warnings']` to flag design-cert use.

# T1-5: change dipole sensitivity constants in one place (scripts/diagnostic_factors.py top section)
#   DIPOLE_TOKAMAK_EQUIVALENT_IP_MA  = 8.0   # beta_N denominator
#   DIPOLE_PSOL_PROXY_FRAC_FUSION    = 0.20  # P_SOL = |Prad| + 0.20*Pfus
#   DIPOLE_PRAD_FRAC_PHEAT           = 0.30  # |Prad| = 0.30*Pheat
```

### Step 7 — Long-term memory recall (Hermes-side)
```bash
# From within Hermes
mcp__mnemosyne__mnemosyne_recall('cycle-6 cross-pollination FPP-NT dipole k_alpha')
# Returns 5+ memories: cycle-6 verdict summary + caveats + dipole design points
```

---

## 🧪 Test inventory (per-tier)

Each test ID links to the function in its file. Use `python tests/<file>::<Txx>` to run a single test.

### Cycle-1: `test_realism_score.py` (11 tests)

| ID | Test | Physics invariant | Threshold |
|---|---|---|---|
| T01 | `test_p_rad_fraction` | \|Prad\|/Pheat ≤ 0.70 (H-mode retention, ITER 1999) | 0.70 |
| T02 | `test_greenwald` | f_GW ≤ 1.00 (Greenwald 1988 NF 28 2199) | 1.00 |
| T03 | `test_q95` | q95 ≥ 3.0 (sawtooth/NTM-free, ITER 1999 §3.5) | 3.0 |
| T04 | `test_beta_n` | β_N ≤ 2.5 NT / 3.5 PT (Marinoni 2021 NF 61 116041) | 2.5 / 3.5 |
| T05 | `test_h98_target` | H98 ≥ 0.95 × H98_target | 0.95 |
| T06 | `test_power_balance` | \|P_SOL_EFL − P_SOL_manual\|/Pheat ≤ 0.20 | 0.20 |
| T07 | `test_tau_e_trio` | max(τ_E)/min(τ_E) ≤ 2.0 across 3 estimators | 2.0 |
| T08 | `test_strictness_levels` | 3 strictness profiles (loose/default/strict) |  |
| T09 | `test_score_one_composite` | score_one composes all 7 checks |  |
| T10 | `test_real_result_json_is_readable` | Real FPP-baseline JSON parses without errors |  |
| T11 | **`test_beta_n_proxy_warning_detected` (cycle-8)** | score_one's `proxy_warnings` list surfaces β_N as PROXY; message contains `PROXY:` substring |

### Cycle-2: `test_radiation_budget.py` (12 tests)

| ID | Test | Physics invariant |
|---|---|---|
| T01 | `test_bremsstrahlung` | brems = `5.35e-37 × ne² × Zeff × √Te × V` (NRL §4.6) |
| T02 | `test_synchrotron_ratio` | sync = 0.10 × P_br (Alb 2010; range 0.05-0.30) |
| T03 | `test_line_radiation_low_T` | L(T) interpolation, low-Te regime |
| T04 | `test_line_radiation_high_T_edge_guard` | 25% edge-volume guard when Te > 5 keV (cycle-8: CLI override) |
| T05 | `test_line_radiation_unknown_species` | Fallback when ADAS lookup missing |
| T06 | `test_line_radiation_no_impurity` | Zero line rad when no impurity (D/T only) |
| T07 | `test_charge_exchange` | 0.10 × P_br (Stolter 2005, FPP-class) |
| T08 | `test_budget_one` | budget_one composes all 4 channels |
| T09 | `test_select_impurity_priority` | Priority order of measurement channels |
| T10 | `test_real_result_json_parses` | Real FPP-baseline JSON parses; 4/4 channels valid |
| T11 | `test_l_line_interp_rolloff` | Exponential rolloff for fully-stripped species |
| T12 | **`test_edge_volume_fraction_cli_override` (cycle-8)** | CLI override 0.10 / 0.25 (default) / 0.50 all give correct × bare; `budget_one()` surfaces `edge_volume_fraction_used` |

### Cycle-3 + 5 + 6 + 7 + 8: `test_diagnostic_factors.py` (17 tests)

| ID | Test | Physics invariant |
|---|---|---|
| T01 | `test_h98_pt_baseline` | PT at δ=+0.30: f = 1.00 (Marinoni 2021) |
| T02 | `test_h98_nt_light` | NT at δ=-0.10: f = 0.860 |
| T03 | `test_h98_nt_deep` | NT at δ=-0.40 (cap): f = 0.890 |
| T04 | `test_h98_no_target_returns_none` | Missing H98_target returns None gracefully |
| T05 | `test_bootstrap_fpp_baseline` | eps ≈ 0.323, β_p ∈ [0.5, 1.5], f_bs ∈ [0.05, 0.60] |
| T06 | `test_bootstrap_missing_inputs` | Missing inputs return None + missing list |
| T07 | `test_cross_machine_table_invariants` | 8-machine cross-machine table (FPP/ITER/SPARC/ARC + variants) |
| T08 | `test_diagnostic_one_composition` | diagnostic_one composes h98_nt + bootstrap |
| T09 | `test_real_fpp_baseline_regression` | Real FPP-baseline matches documented post-fix baseline (cd11cc6) |
| T10 | `test_dipole_q_sci_consistency` | Reactor A: P_fus/P_aux = 14.99 ≈ Q_sci=15 (within 1%) |
| T11 | `test_dipole_wall_loading` | Reactor A avg load = 0.17 MW/m² vs FPP-NT peak 3478 MW/m² (~4 orders of magnitude smaller) |
| T12 | `test_cross_machine_with_dipole` | 11 rows = 8 tokamak + 1 divider + 2 dipole |
| T13 | `test_synthetic_construction_top_level_boolean` (cycle-7) | `synthetic_construction: True` discoverable; alias `_synthetic` preserved |
| T14 | `test_kalpha_internal_consistency` | k_α,3 / k_α,2 = ρ* (Bohm/gyro-Bohm internally consistent to 1e-12) |
| T15 | `test_kalpha_vs_dipole_benchmark` | FPP-NT/dipole k_α ratio in [0.01, 1.0] (Bohm dimensionally consistent) |
| T16 | `test_dipole_residual_reactor_a` | Synthetic dipole: 5 PASS / 0 FAIL / 2 N/A (topology-mismatched) |
| T17 | **`test_dipole_constants_at_module_top` (cycle-8)** | `DIPOLE_TOKAMAK_EQUIVALENT_IP_MA` / `DIPOLE_PSOL_PROXY_FRAC_FUSION` / `DIPOLE_PRAD_FRAC_PHEAT` are at module top; surfaced in dipole-residual notes |

**Run all cycle-6 tests:**
```bash
python tests/test_realism_score.py
python tests/test_radiation_budget.py
python tests/test_diagnostic_factors.py
# Or as a single regression gate (cycle-7 addendum):
./scripts/run_all_realism_tests.sh
```

---

## 🔁 Mnemosyne recall cheatsheet

```bash
# From within Hermes:
mcp__mnemosyne__mnemosyne_recall('cycle-6 cross-pollination FPP-NT dipole k_alpha')
  # → 5 memories: cycle-6 verdict, hard caveat, honest non-result,
  #   Brown 2026 design points, Bohm-like physics assumption

mcp__mnemosyne__mnemosyne_recall('Brown 2026 dipole Reactor A 667 MW levitated')
  # → Reactor A + Reactor B design-point tables

mcp__mnemosyne__mnemosyne_recall('fusion FPP-NT realism score cycle')
  # → cycle-1/2/3/5/6/7 progression + standing-version state
```

---

## ⚠️ What this README does NOT promise

Per the reviewer-audit (`fuse10.docx`) + the standing structural-validation limitation:

1. **No new engine simulations were performed for cycle-6.** Cycle-6 used the existing `outputs/ne0_v6d6k_nanfix2_result.json`. To extend cycle-6 to v1.5.0-* sweeps, re-run scripts against the sweep JSONs.
2. **The dipole cross-pollination is NOT validation.** FPP ρ* = 0.004 is 3× below the DIII-D calibration regime per Marinoni 2026 (arxiv:2603.12494). The 30% absolute k_α uncertainty persists until FPP-class NT data exists.
3. **The synthetic dipole JSON uses inferred profiles, not published.** Brown et al. 2026 do not publish Ψ_0 profiles. All `B0_T`, `Ti0_keV`, `ne`, etc. in `build_synthetic_dipole_json` are engineering estimates. The cycle-7 addendum adds a discoverable `synthetic_construction: True` flag (T1-1 reviewer recommendation) so downstream parsers can detect synthetic data programmatically.

---

## See also

- `~/.hermes/skills/research/v6d7-core-transport-spike/SKILL.md` §"External-reference cross-checks" — cycle-5 + cycle-6 cross-machine regression channels documented in skill form
- `~/.hermes/AppData/Local/.../fuse10_audit.md` — the reviewer-audit (fuse10.docx) that prompted this cycle-7 addendum
- `outputs/CYCLE-6-WRITEUP.md` — full prose with tables, hard caveats, file index
- Mnemosyne memories 58820d...e2de3d8, efdfe37f...0335ef18, e5350f6b...76e43bca (Brown 2026 design points + cycle-6 verdicts)
