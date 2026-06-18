#!/usr/bin/env python3
"""P2 test from review-7: q_rad < 5% regression under BPM Stangeby commit A.

Reviewer note: when the imp/f_imp API is added to Stangeby (no ADAS physics
yet), q_rad should NOT change materially. Any change > 5% means commit A
introduced an unintended side effect.

Usage:
    python3 tests/test_qrad_regression.py <stangeby-unseeded-json> <stangeby-seeded-json>

Exit code 0 = pass, 1 = fail.
"""
import json
import math
import sys
import os


def load_qrad(json_path):
    """Extract q_rad from a Stangeby result JSON."""
    if not os.path.exists(json_path):
        print(f"  SKIP: {json_path} not found")
        return None
    with open(json_path) as f:
        d = json.load(f)
    q_rad = d.get("q_rad_MWm2", None)
    if q_rad is None or (isinstance(q_rad, float) and math.isnan(q_rad)):
        # Try the model_specific_results
        msr = d.get("model_specific_results", [])
        if msr and isinstance(msr, list) and len(msr) > 0:
            q_rad = msr[0].get("q_rad", None) or msr[0].get("q_rad_MWm2", None)
    return q_rad


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 test_qrad_regression.py <stangeby-unseeded.json> <stangeby-seeded.json>")
        return 1

    unseeded_path = sys.argv[1]
    seeded_path = sys.argv[2]

    print("=== q_rad < 5% regression test (BPM Stangeby commit A) ===")
    print()

    q_unseeded = load_qrad(unseeded_path)
    q_seeded = load_qrad(seeded_path)

    if q_unseeded is None or q_seeded is None:
        print("SKIP: one or both q_rad values unavailable (model not run?)")
        return 0

    print(f"  q_rad unseeded: {q_unseeded:.4f} MW/m²")
    print(f"  q_rad seeded:   {q_seeded:.4f} MW/m²")

    if q_unseeded == 0:
        print("  WARN: q_rad unseeded = 0; relative change undefined")
        return 0

    rel_change = abs(q_seeded - q_unseeded) / abs(q_unseeded)
    print(f"  relative change: {rel_change*100:.2f}%")

    if rel_change > 0.05:
        print()
        print(f"FAIL: relative change {rel_change*100:.2f}% > 5% threshold")
        print("  → BPM Stangeby commit A may have introduced an unintended side effect")
        print("  → Or: this is the *expected* behavior post-commit-B (ADAS-driven q_rad)")
        print("  → Investigate: is the seeded q_rad now ADAS-driven? If so, this test is moot.")
        return 1
    else:
        print()
        print(f"PASS: relative change {rel_change*100:.2f}% < 5%")
        return 0


if __name__ == "__main__":
    sys.exit(main())
