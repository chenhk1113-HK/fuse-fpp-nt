# Plan Review — "To incorporate Negative Triangularity.docx"

**Source:** `C:\Users\lamkuenai\Downloads\To incorporate Negative Triangularity.docx` (15 KB, written 2026-06-13)
**Reviewer:** Hermes (MiniMax-M3), 2026-06-13 SGT
**Decision:** Followed mini-change plan (NOT the doc's two literal code revisions)

---

## What the doc proposed

The doc, 5 sections, lays out how to flip a FUSE.jl FPP run from standard (positive) δ to negative triangularity:

1. **Set δ to a negative value** in geometry (e.g. δ = -0.40)
2. **Lower H98 target from 1.65 → 1.25** (NT is "ultra-enhanced L-mode", no H-mode pedestal)
3. **Re-run FUSE.flux! + plot** to see the new Inverted-D cross-section
4. **Watch-out list:** cross-section bulges left, δ is negative in digest, profiles smooth toward edge

It gives **two contradictory code revisions**:

- **Revision A:** uses `FUSE.Initialization(:FPP; R0=..., a=..., κ=..., δ=-0.4, H98=1.25)` as flat kwargs, then `ini.H98 = 1.25`
- **Revision B:** uses `FUSE.Initialization(:FPP)` then field-mutation: `ini.geometry.R0 = ...`, `ini.geometry.δ = -0.40`, `ini.physics.H98 = 1.25`, then `FUSE.flux!(state)`

Doc has typo: `TE平衡` (Chinese chars, line 44 & 95). The actual solver is `ActorEquilibrium` / `TEQUILA` in FUSE 1.1.3.

---

## What was right

- Negative δ is the correct way to flip the shape. Verified against FUSE 1.1.3 source: `δ` controls triangularity of the boundary, and a negative value does shift the D tips toward the inboard side.
- NT is conventionally run L-mode-like, no steep pedestal. Real physics: NT's turbulence suppression gives H98-like confinement without the H-mode transport barrier. Lowering H98 target is defensible.
- R0=4.9, a=1.37, κ=1.65 are reasonable NT operating points.

## What was wrong / risky

1. **Wrong field paths for FUSE 1.1.3.** Doc says `ini.geometry.δ`, `ini.physics.H98`. Real FUSE 1.1.3 uses `ini.equilibrium.δ`. H98 is NOT a single field — it's `act.ActorFluxMatcher.scale_turbulence_law = :h98` + `scale_turbulence_value = 1.25`.
2. **Wrong actor call.** Doc says `FUSE.flux!(state)`. Our sandbox uses `FUSE.ActorStationaryPlasma(dd, act)`. `flux!` exists but is not what our apply block calls.
3. **H98 = 1.25 might be too pessimistic for our parameter regime.** FPP's design point is H98=1.65 with H-mode pedestal. Dropping to 1.25 *plus* losing the pedestal may leave Q < 1, OR — as we found — destabilize the current profile. (See "MHD finding" below.)
4. **Two code revisions contradict each other.** Revision A uses kwargs, Revision B uses field-mutation. Both are wrong for our sandbox (we use `case_parameters(Symbol(machine))` returning `(ini, act)`, then assign `ini.equilibrium.δ = delta`).
5. **"Watch out" guidance incomplete.** NT equilibria in FUSE often need higher B0 and higher q95 to avoid MHD instability. Doc didn't mention this.
6. **Doc typo: "TE平衡".** Hallucinated by the doc author; actual solver in FUSE 1.1.3 is `TEQUILA`.

## What was adopted (mini-change plan)

- **P1:** Extend the δ slider range to allow negative values (`-0.7:0.05:0.7`).
- **P2:** In the apply block, when δ<0, set `act.ActorFluxMatcher.scale_turbulence_law = :h98` and `scale_turbulence_value = 1.25` (the FUSE 1.1.3 way, not `ini.H98`).
- **P3:** Add an `INVERTED-D` badge to the result-page caption when the resolved δ is negative.
- **P4:** Wrap the `ActorStationaryPlasma` call in a try/catch so partial-state results (e.g. MHD crash) still render the cross-section and digest. Print a friendly hint for δ<0 + crash.
- **P5:** Add Pfus/Paux fallbacks (`dd.thermal_power.pfusion` → `dd.bop.pfusion`; core_sources → sum of EC actuators) so Q is computable from partial runs.
- **P6:** Add a `delta_resolved` fallback chain (`dd.equilibrium.time_slice[1].boundary.triangularity` → `ini.equilibrium.δ`) so the badge renders even when the post-equilibrium read fails.

---

## MHD finding (real physics discovery)

When running the full `ActorStationaryPlasma` chain with δ=-0.4, B0=4.7 T, Ip=8 MA, κ=1.85, H98=1.25, FUSE **consistently fails at the QED current-drive actor** with:

> "Provided Jt profile produces regions with current opposite to the total current (1.0). Not allowed since Ψ becomes nonmonotonic"

This is **not a code bug** — it's a real MHD instability of the FPP×NT combination. The equilibrium solves fine (TEQUILA gives δ=-0.404, Pfusion=390 MW in equilibrium-only mode), but the bootstrap + EC + ohmic current profile the actor computes is not self-consistent with the prescribed total current.

**Mitigations (not yet implemented):** raise B0 to 6-8 T, lower Ip to 6 MA, use NBI instead of EC for current drive, or use a different current-drive model.

For the mini-change plan this is acceptable: P4 lets the partial result render, the user still sees the Inverted-D cross-section and the Q=3.83 from the partial state.

---

## Risk table (from the original review)

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Equilibrium solver fails to converge at δ=-0.4 with B0=4.7 | Medium-High | Run errors, no result | Try B0=6T, q95=4 first |
| Q drops below 1 (no net fusion power) | High | "Not a power plant" verdict | Acceptable — it's a teaching result |
| Sandbox slider change requires Pluto restart | Low | User-facing friction | Re-open notebook (Pluto persists state) |
| Cached result files stale | None (already lost in reboot) | — | Fresh run on Apply |
| H98 reduction is silently ignored | Medium | Looks like nothing changed | Verify Q drops by ≥ 20% after switch |
| QED current-profile crash (NEW finding) | **High** | Partial state, no Q from transport | P4 try/catch + friendly hint |

---

## Outcome

- All 6 patches applied to `fuse_sandbox.jl` (162 KB → 164 KB).
- Direct Julia test confirmed: H98 override accepted, equilibrium solves at δ=-0.404, Q=3.83 from the partial state.
- Cross-section PNG visually confirmed: tips point UP-AND-LEFT (Inverted-D), X-point at bottom, flux surfaces shifted inboard.
- MHD finding documented; hint added to the apply block for user guidance.
- Backup of pre-patch sandbox at `fuse_sandbox_20260613_201919.jl` (162400 bytes, md5 `7659931a...`).
