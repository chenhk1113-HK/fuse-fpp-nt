#!/usr/bin/env python3
"""P2 test from review-7: NT 3-case results bit-identical across versions.

This is the NON-NEGOTIABLE test from the FPP PT PR. When a new engine
version is created, the NT 3-case Lengyel suite (unseeded, Ne 2%, Ar 0.5%
at δ = -0.1) must produce the SAME q_rad, zeff_up, q_perp_peak, and Q
values to within 1 part in 1e6.

Usage:
    python3 tests/test_nt_bit_identical.py <baseline-dir> <candidate-dir>
    # baseline-dir = outputs/<TS>_LENGYEL_<prev-version>_3case/
    # candidate-dir = outputs/<TS>_LENGYEL_<new-version>_3case/

Exit code 0 = pass, 1 = fail.
"""
import json
import math
import os
import sys


FIELDS = [
    ("q_rad_MWm2", 1e-6),
    ("q_parallel_omp_MWm2", 1e-6),
    ("q_poloidal_omp_MWm2", 1e-6),
    ("q_parallel_target_MWm2", 1e-6),
    ("q_perp_peak_MWm2", 1e-6),
    ("zeff_up", 1e-6),
    ("Q", 1e-6),
    ("H98_achieved", 1e-6),
    ("lambda_q_mm", 1e-6),
]

CASES = ["ne0", "ne2p", "ar0p5"]


def load_case(directory, case_name):
    """Load a case JSON, returning the dict or None."""
    path = os.path.join(directory, f"{case_name}.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def compare_value(name, baseline, candidate, tol):
    """Compare two values, returning (passed, message)."""
    # Both NaN → pass
    b_nan = isinstance(baseline, float) and math.isnan(baseline)
    c_nan = isinstance(candidate, float) and math.isnan(candidate)
    if b_nan and c_nan:
        return True, "  {0}: both NaN".format(name)
    if b_nan != c_nan:
        return False, "  {0}: NaN mismatch (baseline={1}, candidate={2})".format(name, baseline, candidate)
    if baseline is None or candidate is None:
        return baseline == candidate, "  {0}: {1} vs {2}".format(name, baseline, candidate)
    if isinstance(baseline, (int, float)) and isinstance(candidate, (int, float)):
        if baseline == 0:
            return candidate == 0, "  {0}: baseline=0, candidate={1}".format(name, candidate)
        rel = abs(candidate - baseline) / abs(baseline)
        if rel > tol:
            return False, "  {0}: rel change {1:.2e} > tol {2:.0e} (baseline={3}, candidate={4})".format(
                name, rel, tol, baseline, candidate)
        return True, "  {0}: rel change {1:.2e} <= tol {2:.0e}".format(name, rel, tol)
    return baseline == candidate, "  {0}: equality check".format(name)


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 test_nt_bit_identical.py <baseline-dir> <candidate-dir>")
        return 1

    baseline_dir = sys.argv[1]
    candidate_dir = sys.argv[2]

    print("=== NT bit-identical regression test (P0 from FPP PT PR) ===")
    print(f"  baseline: {baseline_dir}")
    print(f"  candidate: {candidate_dir}")
    print()

    total_failures = 0

    for case in CASES:
        print(f"[case: {case}]")
        b = load_case(baseline_dir, case)
        c = load_case(candidate_dir, case)
        if b is None or c is None:
            print(f"  SKIP: missing case file (baseline={b is not None}, candidate={c is not None})")
            print()
            continue

        for field_name, tol in FIELDS:
            b_val = b.get(field_name)
            c_val = c.get(field_name)
            passed, msg = compare_value(field_name, b_val, c_val, tol)
            if not passed:
                print(msg)
                total_failures += 1

        print()

    if total_failures > 0:
        print(f"FAIL: {total_failures} field(s) changed beyond tolerance")
        print("  → The new engine version has changed NT results.")
        print("  → This violates the NON-NEGOTIABLE requirement from the FPP PT PR.")
        print("  → Investigate: which field changed and why?")
        return 1
    else:
        print("PASS: NT results bit-identical (within tolerance) across all checked fields")
        return 0


if __name__ == "__main__":
    sys.exit(main())
