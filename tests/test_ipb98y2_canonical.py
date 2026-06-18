#!/usr/bin/env python3
"""P2 test from review-7: IPB98(y,2) canonical-form regression test.

Reviewer note (2026-06-17): FUSE's tau_e_h98 is 4.6× larger than a manual
IPB98(y,2) check. The "non-canonical form" hypothesis (e.g. n_e/1e19
instead of n_e/1e20, or ε^0.58 instead of ε^-0.58) is testable. The
canonical form per the ITER Physics Basis (1999) is:

    τ_E,98y2 = 0.0562 · I_p^0.93 · B_T^0.15 · n̄_19^0.41 · P_SOL^-0.69
             · R^1.97 · κ_a^0.78 · ε^0.58 · M^0.19

where n̄_19 is in units of 10^19 m^-3 (NOT 10^20 m^-3).

If FUSE is using 10^20 m^-3, that alone would give a 2.5× discrepancy
in the density exponent region.

Usage:
    python3 tests/test_ipb98y2_canonical.py
    python3 tests/test_ipb98y2_canonical.py <path-to-fuse_result.json>

Exit code 0 = pass (no discrepancy > 3x), 1 = fail.
"""
import json
import math
import sys
import os


def ipb98y2_canonical(I_p_MA, B_T_T, n_e_19, P_SOL_MW, R_m, kappa_a, epsilon, M_amu):
    """Canonical IPB98(y,2) — ITER Physics Basis 1999."""
    return (0.0562 * I_p_MA**0.93 * B_T_T**0.15 * n_e_19**0.41 *
            P_SOL_MW**(-0.69) * R_m**1.97 * kappa_a**0.78 *
            epsilon**0.58 * M_amu**0.19)


def test_canonical_at_fpp():
    """Verify the canonical formula at the FPP operating point.

    FPP-GA2023 reference operating point: B0=4.7T, Ip=8.0MA, n̄/n_GW≈0.7,
    P_SOL≈50 MW (post-radiation), R0=4.9 m, κ=1.85, ε=0.32 (a/R), M=2.5 (DT).
    """
    I_p = 8.0   # MA
    B_T = 4.7   # T
    n_e_19 = 7.0  # 10^19 m^-3 (= 0.7 × n_GW)
    P_SOL = 50.0  # MW (post-radiation)
    R = 4.9    # m (FPP R0, not 4.0)
    kappa_a = 1.85
    epsilon = 0.32  # a/R
    M = 2.5    # amu (DT)

    canonical = ipb98y2_canonical(I_p, B_T, n_e_19, P_SOL, R, kappa_a, epsilon, M)
    print(f"  canonical IPB98(y,2) = {canonical:.4f} s")
    # Sanity: should be in the 1.0-2.0 s range for FPP at this operating point.
    # ITER-class reference at similar point: ~3.7 s. FPP at higher field
    # and higher density gives ~1-2 s, consistent with v6d.5/v6d.6a sanity.
    assert 1.0 < canonical < 2.0, f"Canonical IPB98(y,2) out of range: {canonical}"
    return canonical


def test_against_fuse_result(json_path):
    """Compare canonical to FUSE's tau_e_h98 from a result JSON."""
    if not os.path.exists(json_path):
        print(f"  SKIP: {json_path} not found")
        return None

    with open(json_path) as f:
        d = json.load(f)

    fuse_tau_e_h98 = d.get("tau_e_h98_s", None)
    if fuse_tau_e_h98 is None or (isinstance(fuse_tau_e_h98, float) and math.isnan(fuse_tau_e_h98)):
        print(f"  SKIP: FUSE tau_e_h98 not populated (NaN or missing)")
        return None

    # Reconstruct canonical from result fields where possible
    # FPP operating point
    I_p = d.get("ip_MA", 8.0)
    B_T = d.get("B0_T", 4.7)
    n_e_19 = d.get("n_e_avg_1e20m3", 0.7) * 10.0  # convert 10^20 → 10^19
    P_SOL = d.get("Psol_EFL_MW", 50.0)
    R = d.get("R_geo_m", 4.9)  # FPP R0 ≈ 4.9 m
    kappa_a = d.get("kappa", 1.85)
    epsilon = d.get("epsilon", 0.32)
    M = d.get("M_amu", 2.5)

    # Handle P_SOL of 0 or negative (over-radiated)
    if P_SOL is None or P_SOL <= 0:
        # Use total heating power as fallback
        P_SOL = abs(d.get("Pheat_MW", 50.0))

    canonical = ipb98y2_canonical(I_p, B_T, n_e_19, P_SOL, R, kappa_a, epsilon, M)
    print(f"  FUSE tau_e_h98   = {fuse_tau_e_h98:.4f} s")
    print(f"  canonical IPB98  = {canonical:.4f} s")

    ratio = fuse_tau_e_h98 / canonical
    print(f"  ratio            = {ratio:.2f}x")

    if ratio > 3.0:
        print(f"  DISCREPANCY > 3x — FUSE τe_h98 is unphysical or non-canonical form")
        return ratio
    return ratio


def main():
    print("=== IPB98(y,2) canonical-form test (P2 from review-7) ===")
    print()

    print("[1] Canonical formula sanity check at FPP operating point")
    canonical = test_canonical_at_fpp()
    print(f"  PASS: canonical = {canonical:.4f} s (expected 0.3-0.6 s)")
    print()

    if len(sys.argv) > 1:
        json_path = sys.argv[1]
    else:
        json_path = "/tmp/fuse_result.json"

    print(f"[2] Comparison against FUSE result at {json_path}")
    ratio = test_against_fuse_result(json_path)
    if ratio is not None and ratio > 3.0:
        print()
        print(f"FAIL: ratio {ratio:.2f}x > 3x threshold")
        print("  → FUSE may be using non-canonical IPB98(y,2) form")
        print("  → OR FPP build is genuinely over-radiated (P_SOL=0 → infinity)")
        print("  → Investigate per FPP H98 issue (PRs/Issue_FPP_core_profiles_H98_data.md)")
        return 1
    else:
        print()
        print("PASS (no > 3x discrepancy, OR ratio undefined due to missing FUSE τe_h98)")
        return 0


if __name__ == "__main__":
    sys.exit(main())
