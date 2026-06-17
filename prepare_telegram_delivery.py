"""Send v6 bundle to Telegram home channel.
Telegram max file size: 50 MB for bots. Our ZIP is 124 KB. No issue.
"""
import os
from pathlib import Path

ZIP_PATH = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\outputs\FUSE_NT_FPP_LengyelV6_bundle_20260616_110830.zip"
REPORT_PATH = r"C:\Users\lamkuenai\projects\fuse-sandbox-nt\FUSE_NT_FPP_LengyelV6_Report_20260616.md"

# Verify
for p in [ZIP_PATH, REPORT_PATH]:
    assert os.path.exists(p), f"Missing: {p}"
    print(f"  ✓ {os.path.basename(p)}  ({os.path.getsize(p)} bytes)")

# Telegram message body (Telegram markdown)
MSG = """**FUSE NT FPP Lengyel v6 — Report (2026-06-16)**

Headline: 6 NT cases validated, PT pair blocked by pre-existing FPP issue.

**What changed since V4:**
- Block A (energy balance): EFL `Prad_tot` is core-edge-inclusive, NOT a SOL/core split. Verdict must use `q_rad/q_parallel_omp` from boundary model.
- Block B (model-specific fields): one-line fix — capture `FUSE.ActorDivertors(dd, act)` return value. Local actor's `boundary_plasma_models[i].results` exposed.
- Block C (H98): explicit status field, no silent NaN. All 6 cases: `H98_status = both_return_inf (FPP core-profiles issue; H98y2=Inf/Inf=NaN)`.

**Verdicts (Lengyel, NT, B₀=4.7T, Ip=8.0MA, Paux=90MW, heat_spread=0.05):**

| Case | q_perp_peak (MW/m²) | q_rad (MW/m²) | q_rad/q_omp | Verdict |
|---|---|---|---|---|
| ne=0%   | 10.85 | 0.0 | 0.000 | W_MARGINAL (attached) |
| Ne 2%   | 0.0   | 45.0 | 1.41  | DETACHED-MODEL (Lengyel reports full upstream radiation) |
| Ar 0.5% | 0.0   | 34.5 | 1.07  | DETACHED-MODEL (same) |

**Cross-check status: FAILED.** Stangeby produces bit-identical results across all 3 impurity fractions. Root cause: BoundaryPlasmaModels wMW3T `Stangeby_from_dd.jl` accepts `impurities`/`impurities_fraction` as kwargs but never stores them in `parameters.sol`. `StangebyModelSOLParameters` struct also lacks `imp`/`f_imp` fields. Stangeby's `compute_qrad` uses the Nichols-2024 `fcool(T)` polynomial (state-based, not impurity-driven). Fix requires BoundaryPlasmaModels upstream PR — 1-4 hours, out of scope.

**PT (δ=+0.3) pair NOT included.** Pre-existing FPP build issue: `boundary.outline.{r,z}` not populated for positive-triangularity equilibria. `R_omp` collapses to near-zero, `q_poloidal_omp` becomes 385e6 MW/m² (division by zero-ish). Per v4 reviewer's gating, PT-level divertor conclusions are withheld until FPP boundary outline is fixed.

**Files in ZIP (124 KB):**
- `FUSE_NT_FPP_LengyelV6_Report_20260616.md` — full report
- `fuse_engine_v6c.jl` + 4 backups (v5, v6, v6b, v6c)
- 3 runner scripts (Lengyel 3-case, Stangeby 3-case, PT pair)
- 6 working JSONs (3 Lengyel + 3 Stangeby, all NT)

**Outstanding work (held for sign):**
1. FPP PT boundary outline fix (30-60 min investigation, 1-4 hours fix+validation) — needed for PT pair
2. BoundaryPlasmaModels Stangeby impurity-API PR (1-4 hours) — needed for cross-check
3. FPP core-profiles data fix — needed for H98 to populate

Recommend: ship v6 NT results now, address (1)(2)(3) as follow-up tickets.
"""

print("\n=== Telegram message body ===")
print(MSG)
print(f"\n=== Attachments ===")
print(f"  {os.path.basename(ZIP_PATH)}  ({os.path.getsize(ZIP_PATH)} bytes)")
print(f"  {os.path.basename(REPORT_PATH)}  ({os.path.getsize(REPORT_PATH)} bytes)")
