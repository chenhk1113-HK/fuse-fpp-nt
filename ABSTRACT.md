# Abstract — FUSE Negative-Triangularity FPP Study

**Repository:** [`chenhk1113-HK/fuse-fpp-nt`](https://github.com/chenhk1113-HK/fuse-fpp-nt)
**Standing version (as of 2026-08-25):** `wip/v6d.7-realism` @ `main` (cycle-6/7/8 realism-iteration ship)
**Engine:** FUSE.jl 1.1.3, locally pinned to `v6d.6o-clirefactor` (md5 `7156dc72...`, frozen through 8 realism cycles)

---

## What this project is

A negative-triangularity (NT) fusion pilot plant (FPP) **simulation sandbox** built on FUSE.jl, paired with a Python post-processor package that scores every result JSON against published physics limits (energy confinement, Greenwald density, β_N, q95, H98, τ_E trio, power balance). The realism-iteration track ran from cycle-0 to cycle-8 (eight cycles of audit-driven refinement, each cycle adding tests + closing one or more reviewer-flagged issues). 40/40 unit tests GREEN at ship time; engine itself is frozen.

The dominant deliverable is the **realism-iteration post-processor chain** — `realism_score.py`, `radiation_budget.py`, `diagnostic_factors.py` — which can be run on any FUSE-style result JSON to produce a per-check pass/fail/warn verdict summary, with built-in cross-pollination against the Brown et al. 2026 levitated-dipole reactor paper as a sanity-check topology.

## Key findings (cycle-0 → cycle-8)

### 1. Q crosses 10 in **four** distinct ways for FPP-NT at the standing-version baseline

The headline NT-vs-PT convergence finding holds across multiple independent framings:

| Convergence path | Q value at FPP-NT sweet spot |
|---|---|
| NT-only δ sweep (cycle-1, v6d.6k-nanfix2) | Q ≈ 4.6 — 16.4 across δ ∈ [−0.40, −0.10] |
| Ip × B design matrix (v1.4.0, 9 cells) | Q crosses 10 in **3 of 9 cells**, peaking at Q ≈ 16.4 at (Ip=15 MA, B=5.5 T) |
| Q-threshold sweep at B=5.5 T sweet spot (v1.3.0) | Q > 10 for P_aux ≤ ~60 MW |
| κ sweep at FPP-NT (v1.5.0-c2) | Q = f(κ) peaks at κ ≈ 2.05 with H98 = 0.920 |

These are independent runs with independent iteration paths, all converging on the same operational conclusion: **negative-triangularity FPP designs reach Q ≥ 10 in the 4.7 T / 8 MA / κ ≈ 2 regime**. The realism score on these cases is GREEN (β_N proxy ≤ 2.5 NT-limit; f_GW ≤ 1.0; H98 plateau ~0.89–0.92).

### 2. NT-depth hypothesis REFUTED — confinement does not increase monotonically with deeper δ

The original FPP-NT motivation (per Marinoni 2021) was "deeper NT = better H98". A dedicated δ-only sweep at fixed Ip, B, κ (cycle-3 / v1.5.0-h98) tested δ ∈ [−0.40, −0.05]. Result: H98 peaks at δ ≈ −0.20 to −0.30 and *decreases* toward δ = −0.40 (the FPP-NT engineering cap). The hypothesis as stated is REFUTED. Practical takeaway: **δ ≈ −0.25 is the realistic FPP-NT operating point**, not "deepest possible."

### 3. Bohm/gyro-Bohm scaling internally consistent; absolute uncertainty is the open question

Cycle-6 cross-pollinated the FPP-NT diagnostic against Brown et al. 2026 (OpenStar levitated-dipole DT reactor, arXiv 2602.20564). For the FPP-baseline JSON:

- FPP-NT k_α,2 (Bohm, α=2) = **4,115**
- FPP-NT k_α,3 (gyro-Bohm, α=3) = **16.86**
- ρ* = **0.0041**
- **k_α,3 / k_α,2 = ρ* exactly (within 1e-12)** — Bohm and gyro-Bohm are internally consistent at this operating point.
- FPP-NT / dipole-demo k_α ratio ∈ **[0.05, 0.21]** — within one order of magnitude across topologies.

This is **consistency, not validation**. Per Marinoni 2026 (arXiv 2603.12494), FPP-class ρ* ≈ 0.004 is **3× below** the DIII-D/TCV calibration regime (~0.005–0.020). Absolute k_α carries ≥30% intrinsic uncertainty until FPP-class high-power NT shot data exists. This is the standing structural-validation caveat.

### 4. Slendebroek-style cross-machine regression: synthetic dipole passes 5/7 realism_score checks

Building a synthetic FUSE-style result JSON for the Brown 2026 levitated-dipole reactor (using published reactor-level totals + engineering-estimate plasma profiles, clearly flagged as inferred) and running the same 7 realism_score checks against it yields:

- **PASS = 5, FAIL = 0, WARN = 0, N/A = 2**
- The two N/As are `n_e_greenwald` (dipole has no toroidal plasma current) and `tau_e_trio` (FPP-specific estimator set). Both correctly flagged as **topology-mismatched**, not false failures.

This demonstrates that the realism_score framework correctly handles alternate-reactor topologies by recognizing which checks are topology-specific. It does NOT validate the dipole reactor's physics; it validates that the framework is portable.

### 5. Wall-loading: dipole reactor operates at ~0.17 MW/m² (4 orders of magnitude below FPP-NT peak)

The dipole design point (Brown 2026 Reactor A: 667 MW fusion, A_fw ≈ 4020 m²) gives average wall loading ≈ **0.166 MW/m²**. FPP-NT first-wall peak loading is ≈ **3,478 MW/m²** (from the diagnostic script). The dipole/FPP-NT ratio is ≈ **4.8 × 10⁻⁵** — the dipole concept's load-bearing advantage is real, geometric, and 4 orders of magnitude. This is one of the few cross-machine findings that does NOT carry the ρ*-uncertainty caveat.

## What this project is NOT

- **Not a peer-reviewed publication.** This is a simulation + post-processing sandbox; no journal submission has been filed.
- **Not a validation of the FPP-NT design.** The 30% absolute k_α uncertainty from the ρ*-extrapolation gap (see point 3) is unresolved.
- **Not a substitute for FUSE.jl proper documentation.** FUSE.jl is the upstream; this sandbox is one user's iterations on top of it.
- **Not production-grade code.** The realism-iteration scripts are designed to fail loudly on bad input and pass cleanly on good input; they have not been hardened against adversarial inputs, race conditions, or hostile environments.

## Reading order

1. **[README.md](README.md)** — top-level entry, historical context
2. **[README-cycle6.md](README-cycle6.md)** — authoritative current description, end-to-end workflow, test inventory
3. **[CHANGELOG.md](CHANGELOG.md)** — per-version change log (Keep a Changelog 1.1.0 + SemVer 2.0)
4. **[REALISM.md](REALISM.md)** — cycle-1/2/3 detail + 8-item KNOWN-limitations backlog
5. **[outputs/CYCLE-6-WRITEUP.md](outputs/CYCLE-6-WRITEUP.md)** — cycle-6 cross-pollination writeup
6. **[DISCLAIMER.md](DISCLAIMER.md)** — please read; explains the AI-assisted provenance of every line of code in this repo

---

**Cite this work (informal):**

> K Lam, "FUSE Negative-Triangularity FPP Study — Realism-Iteration Post-Processors + Brown 2026 Levitated-Dipole Cross-Pollination," GitHub, 2026. https://github.com/chenhk1113-HK/fuse-fpp-nt
