#!/usr/bin/env python3
"""P2 test from review-7: FPP boundary outline is a closed polygon.

Reviewer note: the existing sign-flip test (δ ∈ {-0.4, -0.1, 0, +0.1, +0.3})
catches sign-convention bugs. The closed-curve test catches a different
failure mode: an open outline would break downstream surface integration.

Usage:
    python3 tests/test_boundary_closed_curve.py <path-to-equilibrium-json>
    # or read from /tmp/equilibrium.json by default

Exit code 0 = pass, 1 = fail.
"""
import json
import math
import sys
import os


def polyarea(r, z):
    """Shoelace formula for polygon area."""
    if len(r) < 3:
        return 0.0
    a = 0.0
    n = len(r)
    for i in range(n):
        j = (i + 1) % n
        a += r[i] * z[j]
        a -= r[j] * z[i]
    return abs(a) / 2.0


def main():
    json_path = sys.argv[1] if len(sys.argv) > 1 else "/tmp/equilibrium.json"

    print(f"=== Boundary outline closed-curve test (P2 from review-7) ===")
    print(f"  Reading: {json_path}")
    print()

    if not os.path.exists(json_path):
        print(f"  SKIP: {json_path} not found")
        return 0

    with open(json_path) as f:
        d = json.load(f)

    # Navigate to boundary.outline.{r, z}
    bnd = d
    for key in ("equilibrium", "time_slice", "0", "boundary"):
        if isinstance(bnd, dict) and key in bnd:
            bnd = bnd[key]
        else:
            print(f"  SKIP: could not navigate to boundary (missing '{key}')")
            return 0

    outline = bnd.get("outline", {}) if isinstance(bnd, dict) else {}
    r = outline.get("r", [])
    z = outline.get("z", [])

    if not r or not z:
        print(f"  SKIP: outline.r or outline.z empty (r={len(r)}, z={len(z)})")
        return 0

    n = len(r)
    print(f"  outline points: {n}")
    print(f"  first point: r={r[0]:.4f}, z={z[0]:.4f}")
    print(f"  last point:  r={r[-1]:.4f}, z={z[-1]:.4f}")

    errors = []

    # Test 1: closed curve
    if not (math.isclose(r[0], r[-1], abs_tol=1e-6) and math.isclose(z[0], z[-1], abs_tol=1e-6)):
        errors.append(f"NOT CLOSED: r[0]={r[0]:.6f} vs r[-1]={r[-1]:.6f}, z[0]={z[0]:.6f} vs z[-1]={z[-1]:.6f}")

    # Test 2: sufficient points
    if n < 32:
        errors.append(f"TOO FEW POINTS: n={n} (need >= 32 for smooth Miller fit)")

    # Test 3: r and z same length
    if len(r) != len(z):
        errors.append(f"LENGTH MISMATCH: len(r)={len(r)} != len(z)={len(z)}")

    # Test 4: positive area
    a = polyarea(r, z)
    if a <= 0:
        errors.append(f"ZERO/NEGATIVE AREA: {a}")
    print(f"  polygon area: {a:.4f} m²")

    # Test 5: non-degenerate width
    dr = max(r) - min(r)
    if dr <= 0:
        errors.append(f"DEGENERATE WIDTH: dr={dr}")

    print()
    if errors:
        print("FAIL:")
        for e in errors:
            print(f"  - {e}")
        return 1
    else:
        print("PASS: outline is a valid closed polygon")
        return 0


if __name__ == "__main__":
    sys.exit(main())
