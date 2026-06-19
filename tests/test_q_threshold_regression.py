#!/usr/bin/env python3
"""v1.3.0 Q-Threshold Sweep regression test.

Verifies the core v1.3.0 finding: all 9 Paux values produce BIT-IDENTICAL
output, confirming the FPP source-clamp hypothesis.

Run with:  python tests/test_q_threshold_regression.py
Exit 0 on pass, non-zero on fail.
"""
import json
import os
import sys
from pathlib import Path

WSL_BASE = Path("/home/lamkuenai/outputs/q_threshold_scan")
PAUX_LIST = [30, 50, 70, 90, 110, 130, 150, 170, 200]

# Reference values from the v1.2.0 B=5.5T sweet spot baseline.
# All 9 runs MUST match these within float tolerance.
EXPECTED = {
    "Q": 5.3609,
    "H98": 1.1500,
    "W_th_MJ": 136.026,
    "Te0_keV": 22.660,
    "fGW": 0.883,
    "Pfus_MW": 278.410,
    "Paux_absorbed_MW": 51.933,
    "q95": 3.414,
    "ne0": 1.352e20,
    "tau_e_imas_h98_s": 1.4502,  # IMAS H98 confinement time (actual JSON key)
    "tau_e_efl_s": 1.6673,      # EFL confinement time
}

TOLERANCE_REL = 1e-3  # 0.1% relative tolerance for all checks


def main() -> int:
    n_pass = 0
    n_fail = 0
    errors = []

    # Load all 9 runs
    runs = []
    for paux in PAUX_LIST:
        fp = WSL_BASE / f"paux_{paux}MW" / "ne0_v6d6o_clirefactor_result.json"
        if not fp.exists():
            errors.append(f"MISSING: {fp}")
            n_fail += 1
            continue
        with open(fp) as f:
            d = json.load(f)
        runs.append((paux, d))

    print(f"Loaded {len(runs)}/9 runs from {WSL_BASE}")
    if len(runs) != 9:
        errors.append(f"Expected 9 runs, got {len(runs)}")
        n_fail += 1

    # Test 1: every run has run_status=OK
    print("\n=== Test 1: run_status == 'OK' for all 9 ===")
    for paux, d in runs:
        st = d.get("run_status")
        if st == "OK":
            print(f"  Paux={paux:>3} MW: run_status=OK  [PASS]")
            n_pass += 1
        else:
            print(f"  Paux={paux:>3} MW: run_status={st}  [FAIL]")
            errors.append(f"Paux={paux}: run_status={st}")
            n_fail += 1

    # Test 2: every run matches the reference value for each metric (within tolerance)
    print("\n=== Test 2: every run matches expected v1.2.0 B=5.5T baseline ===")
    for paux, d in runs:
        all_ok = True
        for key, expected in EXPECTED.items():
            actual = d.get(key)
            if actual is None:
                # Try nested H98_diag.tau_e_s
                if key == "tau_e_efl_s":
                    actual = (d.get("H98_diag") or {}).get("tau_e_s")
            if actual is None:
                print(f"  Paux={paux:>3} MW: {key}=None  [FAIL]")
                all_ok = False
                continue
            try:
                af = float(actual)
                ef = float(expected)
                if ef == 0:
                    rel_diff = abs(af - ef)
                else:
                    rel_diff = abs(af - ef) / abs(ef)
                if rel_diff > TOLERANCE_REL:
                    print(f"  Paux={paux:>3} MW: {key}={af:.4g} expected={ef:.4g} rel_diff={rel_diff:.2e}  [FAIL]")
                    all_ok = False
            except (ValueError, TypeError):
                print(f"  Paux={paux:>3} MW: {key}={actual!r} not numeric  [FAIL]")
                all_ok = False
        if all_ok:
            print(f"  Paux={paux:>3} MW: all {len(EXPECTED)} metrics within 0.1% of baseline  [PASS]")
            n_pass += 1
        else:
            errors.append(f"Paux={paux}: one or more metrics outside 0.1% tolerance")
            n_fail += 1

    # Test 3: BIT-IDENTICAL across the 9 runs (the headline finding)
    print("\n=== Test 3: ALL 9 RUNS ARE BIT-IDENTICAL (the source-clamp finding) ===")
    first_d = runs[0][1]
    for paux, d in runs[1:]:
        all_identical = True
        for key in ["Q", "H98", "W_th_MJ", "Te0_keV", "fGW", "Pfus_MW",
                    "Paux_absorbed_MW", "q95", "ne0", "tau_e_imas_h98_s"]:
            a = first_d.get(key)
            b = d.get(key)
            if a is None or b is None:
                continue
            try:
                af = float(a)
                bf = float(b)
                # Bit-identical means float equality
                if af != bf:
                    all_identical = False
                    print(f"  Paux={paux:>3} MW: {key}={bf!r} differs from Paux=30: {af!r}  [FAIL]")
                    break
            except (ValueError, TypeError):
                pass
        if all_identical:
            print(f"  Paux={paux:>3} MW: identical to Paux=30 within all 10 spot-checked fields  [PASS]")
            n_pass += 1
        else:
            errors.append(f"Paux={paux}: differs from Paux=30 (source-clamp violated)")
            n_fail += 1

    # Test 4: P_aux absorbed clamped at 51.93 MW regardless of requested
    print("\n=== Test 4: P_aux_absorbed clamped at ~51.93 MW ===")
    for paux, d in runs:
        pabs = d.get("Paux_absorbed_MW")
        preq = d.get("Paux_requested_MW")
        if pabs is not None and abs(pabs - 51.933) < 0.01:
            print(f"  Paux={paux:>3} MW: requested={preq}, absorbed={pabs:.3f}  [PASS]")
            n_pass += 1
        else:
            print(f"  Paux={paux:>3} MW: requested={preq}, absorbed={pabs}  [FAIL]")
            errors.append(f"Paux={paux}: absorbed={pabs} not at 51.93 clamp")
            n_fail += 1

    # Test 5: divertor status is FIELDS_MISSING (slcoupled doesn't write target fields)
    print("\n=== Test 5: divertor_status == 'FIELDS_MISSING' (slcoupled gap, expected) ===")
    for paux, d in runs:
        ds = d.get("divertor_status")
        if ds == "FIELDS_MISSING":
            print(f"  Paux={paux:>3} MW: divertor_status=FIELDS_MISSING  [PASS]")
            n_pass += 1
        else:
            print(f"  Paux={paux:>3} MW: divertor_status={ds}  [FAIL]")
            errors.append(f"Paux={paux}: divertor_status={ds} (expected FIELDS_MISSING)")
            n_fail += 1

    # Test 6: H98 sanity check is "consistent"
    print("\n=== Test 6: H98_sanity == 'consistent' ===")
    for paux, d in runs:
        sanity = (d.get("H98_sanity") or {}).get("discrepancy_flag")
        if sanity == "consistent":
            print(f"  Paux={paux:>3} MW: H98_sanity=consistent  [PASS]")
            n_pass += 1
        else:
            print(f"  Paux={paux:>3} MW: H98_sanity={sanity}  [FAIL]")
            errors.append(f"Paux={paux}: H98_sanity={sanity}")
            n_fail += 1

    # Summary
    print(f"\n{'='*60}")
    print(f"TOTAL: {n_pass} pass, {n_fail} fail")
    print(f"{'='*60}")
    if errors:
        print("\nERRORS:")
        for e in errors:
            print(f"  - {e}")
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
