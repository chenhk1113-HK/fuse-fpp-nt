# P2 Test Specs from `consider these.docx` Review (2026-06-17)

**Status:** Reference file, not yet integrated into PR descriptions. Use when/if the v6d.6e artifacts are filed upstream.

**Source:** Reviewer's specific test suggestions in the third review of v6d.6e upstream package.

---

## 1. IPB98(y,2) Canonical Coefficient Test (FPP H98 Issue)

**Location:** Append to `Issue_FPP_core_profiles_H98_data.md` → "Diagnostic Script" section, or as a separate unit test in FPP test suite.

**Rationale:** Reviewer notes that FUSE's `tau_e_h98` is 4.6× larger than the manual IPB98(y,2) check. The "non-canonical form" hypothesis (e.g., n_e/1e19 instead of n_e/1e20, or ε^0.58 instead of ε^-0.58) is testable. Canonical form per ITER Physics Basis:

```julia
# Canonical IPB98(y,2) — ITER Physics Basis
# τ_E,98y2 = 0.0562 · I_p^0.93 · B_T^0.15 · n̄_19^0.41 · P_SOL^-0.69 · R^1.97 · κ_a^0.78 · ε^0.58 · M^0.19
# where n̄_19 is in units of 10^19 m⁻³ (NOT 10^20 m⁻³)
function ipb98y2_canonical(I_p_MA, B_T_T, n_e_19, P_SOL_MW, R_m, kappa_a, epsilon, M_amu)
    return 0.0562 * I_p_MA^0.93 * B_T_T^0.15 * n_e_19^0.41 *
           P_SOL_MW^(-0.69) * R_m^1.97 * kappa_a^0.78 *
           epsilon^0.58 * M_amu^0.19
end

@testset "IPB98(y,2) canonical form" begin
    # FPP-GA2023 operating point
    I_p = 8.0   # MA
    B_T = 4.7   # T
    n_e_19 = 7.0  # 10^19 m⁻³ (≈ 0.7 × n_GW)
    P_SOL = 50.0  # MW (post-radiation)
    R = 4.0    # m
    kappa_a = 1.85
    epsilon = 0.32  # a/R
    M = 2.5    # amu (DT)

    canonical = ipb98y2_canonical(I_p, B_T, n_e_19, P_SOL, R, kappa_a, epsilon, M)

    # Compare against FUSE's tau_e_h98 (IMAS-form, possibly non-canonical)
    fuse_implementation = FUSE.ipb98y2(act).tau_e

    # If FUSE is using 10^20 m⁻³ (n_e_20 = 0.7), the density-exponent region
    # alone would give 2.5× discrepancy.
    # FUSE's IMAS path may be correct for IMAS standards but not for the
    # ITER Physics Basis canonical form.
    @test canonical ≈ 0.45 atol=0.01  # Expected ≈ 0.45 s
    @test fuse_implementation > 2.0    # Confirms the discrepancy
end
```

**Note:** If this test fails as expected, that's not a bug in FUSE — it's evidence the FPP H98 issue is in the IMAS path of FUSE, not in the canonical IPB98(y,2) path. The test is diagnostic, not normative.

---

## 2. q_rad < 5% Regression Test (BPM Stangeby Commit A)

**Location:** Append to `PR_Description_BoundaryPlasmaModels_Stangeby.md` → "Test Plan" section, commit A block.

**Rationale:** Reviewer wants the "no regression" claim for q_rad (unseeded → Ne 2%) to be verifiable in CI. Reviewer's specific suggested form:

```julia
@testset "q_rad no-regression under commit A" begin
    r_unseeded = run_stangeby(imp=[])
    r_ne2p     = run_stangeby(imp=[:Ne], f_imp=[0.02])

    # q_rad should not change materially when only the imp/f_imp API
    # is added (no ADAS physics yet). Any change > 5% means commit A
    # introduced an unintended side effect.
    rel_change = abs(r_ne2p.q_rad - r_unseeded.q_rad) / r_unseeded.q_rad
    @test rel_change < 0.05
end
```

**Note:** Currently the Stangeby runner is gated behind the BPM PR. This test would only run after commit A is merged. The v6d.6e runner (`scripts/run_v6d6b_stangeby_3case.sh`) is dormant on this gate.

---

## 3. Closed-Curve Test (FPP PT PR)

**Location:** Append to `PR_Description_FPP_PT_boundary_outline.md` → "Test Plan" section, after the sign-flip test.

**Rationale:** Reviewer notes that an open outline would break downstream surface integration. The ≥ 32-point requirement is about smoothness, but the closure requirement is about validity.

```julia
@testset "Boundary outline is a closed curve" begin
    bnd = build_boundary_outline(act; n_points=64)

    # First and last point must match (closed curve)
    @test bnd.outline.r[1] ≈ bnd.outline.r[end] atol=1e-6
    @test bnd.outline.z[1] ≈ bnd.outline.z[end] atol=1e-6

    # Sanity: must be a valid polygon (area > 0, no self-intersections)
    @test polyarea(bnd.outline.r, bnd.outline.z) > 0

    # Sanity: ≥ 32 points (smoothness for Miller fit)
    @test length(bnd.outline.r) >= 32
end
```

**Note:** Pairs with the existing sign-flip test (δ ∈ {-0.4, -0.1, 0, +0.1, +0.3}). The closed-curve test catches a different failure mode (boundary construction bug vs. sign convention bug).

---

## 4. Option B Guidance Text (FPP PT PR + FUSE-side docs)

**Location:** Append to `PR_Description_FPP_PT_boundary_outline.md` → "Documentation Impact" section, AND add a note to FUSE's `ActorDivertors` docstring.

**Rationale:** Reviewer notes that downstream consumers need explicit guidance on how to behave when `optionB_outline_used = true`. The fallback is "diagnostic only, not design values" but that's not visible to consumers.

**Text to add to PR Description:**

```markdown
### Documentation Impact (FUSE-side)

Add a note to `ActorDivertors` docstring:

> When `optionB_outline_used = true`, divertor heat-flux results must
> be treated as order-of-magnitude estimates only. Do not use for
> design, publication, or cross-machine comparison. The fallback
> R_omp_fallback = R0 + a_minor is approximate and does not capture
> triangularity, X-point geometry, or strike-point location.
>
> If your workflow depends on accurate divertor physics (e.g.,
> heat-flux width scaling, target loading, detachment thresholds),
> do not use configurations that trigger optionB. Report
> `optionB_outline_used` in any downstream analysis.
```

---

## Notes on Integration

- These tests do **NOT** block v6d.6e. They are P2 — the P0 is filing.
- When/if the v6d.6e artifacts are filed upstream, these test specs can be dropped into the corresponding PR bodies as "additional test suggestions from internal review."
- The IPB98(y,2) test (#1) is the most valuable — it's diagnostic and could identify the FPP H98 root cause in <1 day of investigation.
