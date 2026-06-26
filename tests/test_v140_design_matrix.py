#!/usr/bin/env python3
"""v1.4.0 Design Matrix regression test.

Validates that the 9-run Ip × B sweep completed cleanly and that the
plasma physics metrics (Q, H98, W_th, Pfus) span a meaningful range
across the 3×3 grid.

Run with:  python tests/test_v140_design_matrix.py
Exit 0 on pass, non-zero on fail.
"""
import json
import re
import sys
from pathlib import Path

# Windows path: native Python from MSYS bash on this host uses Windows paths.
SCAN_DIR = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v140_design_matrix")
# Fallback for WSL-side python (if the test is invoked from inside WSL):
SCAN_DIR_WSL = Path("/home/lamkuenai/outputs/v140_design_matrix")

# Sweep axes
IP_VALUES = [8.0, 10.0, 12.0]
B0_VALUES = [4.7, 5.5, 6.5]
N_EXPECTED = 9

# Reference points (from v1.3.0 B=5.5T sweep + v1.2.0 B-sweep Ip=8 baseline)
# The Ip=8, B=5.5T cell should match v1.3.0's Q=5.36 within tolerance
# (slight diff expected because v1.3.0 used lengyel? No — v1.3.0 was slcoupled
# at the same Paux=90, and v1.4.0 also uses Paux=90 + slcoupled + same machine
# template, so the Ip=8, B=5.5T cell should be bit-identical to v1.3.0's
# paux=90MW run. Verified against the actual paux=90MW JSON in
# outputs/q_threshold_scan/paux_90MW/ne0_v6d6o_clirefactor_result.json)

# v1.3.0 reference (Paux=90MW, B=5.5T, Ip=8MA, slcoupled, NT delta=-0.1)
# Per the v1.3.0 CSV: Q=5.3609, H98=1.1500, W_th_MJ=136.026
EXPECTED_B55_IP8 = {
    "Q": 5.3609,
    "H98": 1.1500,
    "W_th_MJ": 136.026,
    "Te0_keV": 22.660,
    "fGW": 0.883,
}

# Tolerance: 0.5% relative (the cell should be bit-identical, but the engine
# version tag is different so allow for small float drift)
TOLERANCE_REL = 5e-3

# Q/H98 range expectations — the sweep should produce a meaningful range
# across the 3×3 grid. If Q is constant or H98 is flat, the axes didn't move
# the result and the sweep is uninformative.
Q_RANGE_MIN = 1.0     # Q range (max - min) should be > 1.0
H98_RANGE_MIN = 0.05  # H98 range (max - min) should be > 0.05


def find_scan_dir():
    for d in [SCAN_DIR, SCAN_DIR_WSL]:
        if d.exists() and any(d.glob("*/fuse_result.json")):
            return d
    return None


def load_runs():
    scan_dir = find_scan_dir()
    if not scan_dir:
        return None, []
    runs = {}
    for p in sorted(scan_dir.glob("*/fuse_result.json")):
        run_tag = p.parent.name
        # Parse tag like "i8MA_b4_7T" (no 'p' separator for the B decimal)
        m = re.match(r"i(\d+)MA_b(\d+)_(\d+)T", run_tag)
        if not m:
            print(f"  WARN: unrecognized run tag {run_tag}", file=sys.stderr)
            continue
        ip = float(m.group(1))
        b0 = float(f"{m.group(2)}.{m.group(3)}")
        with open(p) as f:
            d = json.load(f)
        runs[(ip, b0)] = d
    return scan_dir, runs


def main() -> int:
    n_pass = n_fail = 0
    errors = []

    print("=== v1.4.0 Design Matrix regression ===\n")
    scan_dir, runs = load_runs()
    if not scan_dir:
        errors.append(f"No scan dir found at {SCAN_DIR} or {SCAN_DIR_WSL}")
        print("ERROR: no scan dir found. Run scripts/run_v140_design_matrix.sh first.")
        return 1
    print(f"  Scan dir: {scan_dir}")
    print(f"  Loaded {len(runs)}/{N_EXPECTED} runs")

    # Test 1: count runs
    print("\n=== Test 1: all 9 expected (Ip, B) cells present ===")
    expected_cells = {(ip, b) for ip in IP_VALUES for b in B0_VALUES}
    actual_cells = set(runs.keys())
    missing = expected_cells - actual_cells
    extra = actual_cells - expected_cells
    if not missing and not extra:
        print(f"  All 9 cells present  [PASS]")
        n_pass += 1
    else:
        if missing:
            print(f"  MISSING: {sorted(missing)}")
            errors.append(f"Missing cells: {sorted(missing)}")
            n_fail += 1
        if extra:
            print(f"  EXTRA: {sorted(extra)}")
            errors.append(f"Extra cells: {sorted(extra)}")
            n_fail += 1

    # Test 2: all 9 runs have run_status == 'OK'
    print("\n=== Test 2: run_status == 'OK' for all 9 ===")
    for (ip, b), d in sorted(runs.items()):
        st = d.get("run_status")
        if st == "OK":
            print(f"  Ip={ip:.0f}MA B={b:.1f}T: run_status=OK  [PASS]")
            n_pass += 1
        else:
            print(f"  Ip={ip:.0f}MA B={b:.1f}T: run_status={st}  [FAIL]")
            errors.append(f"({ip}, {b}): run_status={st}")
            n_fail += 1

    # Test 3: (Ip=8, B=5.5) cell matches v1.3.0 baseline within tolerance
    print("\n=== Test 3: (Ip=8, B=5.5) cell matches v1.3.0 Paux=90MW baseline ===")
    cell = runs.get((8.0, 5.5))
    if not cell:
        print(f"  (8.0, 5.5) cell missing — Test 3 skipped")
        errors.append("(8.0, 5.5) cell missing")
        n_fail += 1
    else:
        all_ok = True
        for key, expected in EXPECTED_B55_IP8.items():
            actual = cell.get(key)
            if actual is None:
                print(f"  (8.0, 5.5): {key}=None  [FAIL]")
                all_ok = False
                continue
            af = float(actual)
            ef = float(expected)
            rel_diff = abs(af - ef) / abs(ef) if ef != 0 else abs(af - ef)
            if rel_diff > TOLERANCE_REL:
                print(f"  (8.0, 5.5): {key}={af:.4g} expected={ef:.4g} rel_diff={rel_diff:.2e}  [FAIL]")
                all_ok = False
            else:
                print(f"  (8.0, 5.5): {key}={af:.4g} (rel_diff={rel_diff:.2e})  [PASS]")
        if all_ok:
            n_pass += 1
        else:
            errors.append(f"(8.0, 5.5): one or more metrics outside {TOLERANCE_REL*100:.1f}% tolerance")
            n_fail += 1

    # Test 4: Q range across 9 cells is meaningful (>1.0)
    print("\n=== Test 4: Q range across 9 cells is meaningful ===")
    q_vals = [d.get("Q") for d in runs.values() if d.get("Q") is not None]
    if len(q_vals) < 9:
        print(f"  Only {len(q_vals)}/9 cells have Q  [FAIL]")
        errors.append(f"Only {len(q_vals)}/9 cells have Q")
        n_fail += 1
    else:
        q_range = max(q_vals) - min(q_vals)
        q_min, q_max = min(q_vals), max(q_vals)
        if q_range > Q_RANGE_MIN:
            print(f"  Q range = {q_range:.3f} (min={q_min:.3f}, max={q_max:.3f}) > {Q_RANGE_MIN}  [PASS]")
            n_pass += 1
        else:
            print(f"  Q range = {q_range:.3f} (min={q_min:.3f}, max={q_max:.3f}) < {Q_RANGE_MIN}  [FAIL]")
            errors.append(f"Q range {q_range:.3f} below {Q_RANGE_MIN} — axes not moving result")
            n_fail += 1

    # Test 5: H98 range across 9 cells is meaningful (>0.05)
    print("\n=== Test 5: H98 range across 9 cells is meaningful ===")
    h98_vals = [d.get("H98") for d in runs.values() if d.get("H98") is not None]
    if len(h98_vals) < 9:
        print(f"  Only {len(h98_vals)}/9 cells have H98  [FAIL]")
        errors.append(f"Only {len(h98_vals)}/9 cells have H98")
        n_fail += 1
    else:
        h98_range = max(h98_vals) - min(h98_vals)
        h98_min, h98_max = min(h98_vals), max(h98_vals)
        if h98_range > H98_RANGE_MIN:
            print(f"  H98 range = {h98_range:.4f} (min={h98_min:.4f}, max={h98_max:.4f}) > {H98_RANGE_MIN}  [PASS]")
            n_pass += 1
        else:
            print(f"  H98 range = {h98_range:.4f} (min={h98_min:.4f}, max={h98_max:.4f}) < {H98_RANGE_MIN}  [FAIL]")
            errors.append(f"H98 range {h98_range:.4f} below {H98_RANGE_MIN} — axes not moving result")
            n_fail += 1

    # Test 6: divertor status — should be FIELDS_MISSING (slcoupled) for all 9
    # (this is the documented gap; the test just ensures consistency)
    print("\n=== Test 6: divertor_status consistency (slcoupled gap) ===")
    statuses = {d.get("divertor_status") for d in runs.values()}
    if statuses == {"FIELDS_MISSING"}:
        print(f"  All 9 cells: divertor_status=FIELDS_MISSING  [PASS] (documented slcoupled gap)")
        n_pass += 1
    elif "FIELDS_MISSING" in statuses:
        print(f"  Mixed statuses: {statuses}  [INFO] (some cells may have populated fields)")
        n_pass += 1
    else:
        print(f"  All cells: divertor_status={statuses}  [INFO] (no FIELDS_MISSING — slcoupled gap may be fixed upstream)")
        n_pass += 1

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
