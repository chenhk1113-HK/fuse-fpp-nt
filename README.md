# FUSE Negative-Triangularity FPP Study — Source Bundle

Session: 2026-06-15 (initial sandbox) → 2026-08-25 (cycle-6/7/8 realism-iteration ship)
Operator: K Lam / Hermes
Engine: FUSE v1.1.3 (lR86C), WSL2 Ubuntu on Windows 10 host

---

## 🚨 **Current state — please read `README-cycle6.md` first**

This repository is at **`wip/v6d.7-realism`**, commit `f6cb400`, **40/40 unit tests GREEN**.
The cycle-6/7/8 realism-iteration work (cross-pollination against Brown et al. 2026
levitated-dipole DT reactor paper, plus reviewer-audit follow-ups) is the active development line.

**👉 For the authoritative current description, see [`README-cycle6.md`](README-cycle6.md).**

That doc has:
- Standing-version metrics (engine MD5, branch, commit, cycle count, test totals)
- File index (narrative docs, scripts, tests, engine backups)
- End-to-end CLI workflow (engine run → realism_score → radiation_budget → diagnostic_factors)
- Per-test physics-invariant inventory (all 40 tests)
- Mnemosyne recall cheatsheet for cross-session memory
- Explicit "what this README does NOT promise" section (structural-validation caveat)

**👉 New visitors — please read these two documents first:**
- **[`ABSTRACT.md`](ABSTRACT.md)** — key findings summary (Q crosses 10 in four ways, NT-depth REFUTED, Bohm/gyro-Bohm consistency, dipole 5/7 cross-machine regression, dipole/FPP wall-loading ratio).
- **[`DISCLAIMER.md`](DISCLAIMER.md)** — AI-assisted provenance. **This entire repo was generated out of personal curiosity by an operator with no formal training in plasma physics, using Hermes Agent with MiniMax M3 as the primary coder and other AI systems as reviewers. Everything in this repo should be independently verified before being cited or relied upon.**

The remainder of THIS file is the **historical June-15 session log** kept for archaeology. The Tier-1 / Tier-2 sweep runners referenced below are from the original 2026-06-15 NT-sweep work, not the realism iteration.

---

## Contents (historical, 2026-06-15 session)

```
fuse-sandbox-nt/
├── code/
│   ├── server/
│   │   ├── fuse_engine.jl          ← main engine (42,095 bytes, 875 lines)
│   │   ├── fuse_server.py          ← optional HTTP server
│   │   ├── run_nt_sweep_T1.sh      ← original Tier 1 sweep
│   │   ├── run_nt_sweep_T1_P1.sh   ← Tier 1 with P1 fix (the good one)
│   │   ├── run_nt_sweep_T2_Ne.sh   ← Tier 2 Ne sweep (built, never launched)
│   │   └── ... other scripts
│   ├── build_report.py             ← builds the report PDF
│   ├── build_code_pdf.py           ← builds the code PDF
│   ├── engineering_gate_v3.py      ← P_sol/R₀ post-processor
│   ├── run_t2_lengyel.sh           ← Lengyel attempt (killed)
│   ├── run_all_t2_and_pt.sh        ← combined runner
│   ├── tabulate_results.jl         ← Julia result tabulation
│   └── ...
├── outputs/                        ← all run output directories
│   ├── 20260615_DIVFIX_FPP_b4.7_i8.0_dn0p10_ne2pct_sl/  ← Ne smoke test
│   ├── 20260615_PT_FPP_b4.7_i8.0_dp0p30_sl/             ← PT reference
│   ├── 20260615_T2LENGYEL_*/                              ← Lengyel attempt
│   ├── 20260615_T2AR_*/                                   ← slcoupled Ar sweep
│   └── ...
├── sweep_sweepT1P1_20260615.csv    ← Tier 1 results (4/4 converged)
├── sweep_sweepT1_20260615.csv      ← pre-P1 results (Q-wall at δ=-0.4)
├── FUSE_NT_FPP_Report_20260615.pdf  ← the main report (this session)
└── FUSE_NT_FPP_Engine_Code_20260615.pdf  ← syntax-highlighted engine
```

## How to reproduce

```bash
# Tier 1 sweep (4 δ values, ~64 min wall, sequential)
cd /home/lamkuenai
bash /home/lamkuenai/projects/fuse-sandbox-nt/code/server/run_nt_sweep_T1_P1.sh

# PT reference (δ=+0.3, ~16 min)
julia fuse_engine.jl --machine FPP --ip 8.0 --b0 4.7 --paux 90 \
    --kappa 1.85 --delta 0.3 --q95 3.5 --df 0.5 \
    --divertor-model lengyel --ne-fraction 0.02 \
    --output-dir /path/to/output

# Ne 2% smoke test
julia fuse_engine.jl --machine FPP --ip 8.0 --b0 4.7 --paux 90 \
    --kappa 1.85 --delta -0.1 --q95 3.5 --df 0.5 \
    --divertor-model slcoupled --ne-fraction 0.02 \
    --output-dir /path/to/output
```

## Engine patches applied in this session

### P1 — QED Q fix
- **Bug:** `gather_result()` was writing into `dd.thermal_power.pfusion` and
  `dd.core_sources.summary.heating_current_drive.power_launched`, leaving residue
  that broke QED's J_t non-monotonicity check on subsequent actor calls.
- **Fix:** read all values via `IMAS.ExtractFunctionsLibrary` (`g(:Pfusion)`,
  `g(:Paux_tot)`, `g(:Pheat)`). Never write to `dd` from `gather_result`.
- **Impact:** δ=-0.4 now converges (was NaN). All 4 Tier 1 δ values produce
  clean Q values.

### P2 — Divertor wiring
- Added `FUSE.ActorDivertors(dd, act)` call after `ActorStationaryPlasma`.
- Added 4 new CLI args: `--divertor-model`, `--ne-fraction`, `--ar-fraction`,
  `--heat-spread`.
- Wrapped in try/catch fail-safe so a divertor crash doesn't kill the rest.
- Use atomic symbol `:ne` (not `:neon`) — FUSE rejects `:neon` with
  `AssertionError: Element neon not found`.

### P3 — Divertor field extraction
- **Bug:** 5 of 6 divertor fields returned NaN (only `lambda_q_mm` worked).
- **Root cause:** FUSE stores target scalars as `target.<field>.data[1]`
  (IDSRealArray), not `target.<field>[]` (struct). See FUSE source
  `divertors_actor.jl` lines 137–155.
- **Fix:** switched all 5 reads to `.data[1]`.
- **Verified:** smoke test (Ne 2%, slcoupled) gives:
  - `q_perp_peak_MWm2 = 1.35`
  - `q_par_peak_MWm2 = 38.7`
  - `P_sol_to_target_MW = 0.5`
  - `wetted_area_m2 = 0.030`
  - `power_incident_MW = 0.040`
  - `lambda_q_mm = 1.09`

## BoundaryPlasmaModels upstream bugs (open)

### Bug 1: slcoupled Te_up / ne_up swap
- File: `BoundaryPlasmaModels/wMW3T/src/SLCoupledBoundary/SLCoupled_from_dd.jl:75`
- Code: `p.sol.Te_up = density; p.sol.ne_up = temperature` (should be swapped)
- Symptom: 3 Ar runs (0%, 0.5%, 1%) give identical q_par_peak = 38.7 MW/m²
- Fix: 2-line patch, ~2 min
- Workaround: use Lengyel (but see Bug 2)

### Bug 2: Lengyel doesn't write to dd.divertors
- The Lengyel model returns a private `LengyelHeatFluxModel` struct.
- It does NOT populate `dd.divertors.target[].power_flux_peak.data[1]`.
- Workaround: capture `actor.results` in engine and extract from Lengyel struct.
- Estimated fix: 15 min code change.

## Tier 1 results (Q vs δ, the headline)

| δ | Q | P_fus (MW) | P_aux (MW) | P_rad (MW) | T_e0 (keV) | T_i0 (keV) | Wall (s) |
|---|---|---|---|---|---|---|---|
| -0.1 | 4.64 | 241.0 | 51.9 | -252.2 | 20.99 | 17.60 | 918 |
| -0.2 | 4.17 | 216.4 | 51.9 | -354.0 | 20.98 | 17.29 | 940 |
| -0.3 | 3.87 | 200.9 | 51.9 | -464.5 | 20.33 | 16.87 | 919 |
| -0.4 | 3.83 | 199.1 | 51.9 | -619.4 | 19.94 | 16.55 | 942 |

PT reference (δ=+0.3, same operating point): **Q = 6.37**, ratio Q_PT/Q_NT = 1.37×.
The earlier review's "PT 5× NT Q" claim is **falsified**.

## Contact

For questions about this bundle, see the main report PDF.
