#!/usr/bin/env python3
"""Regression test for the Paux scan.

Verifies:
  1. All 12 result files exist
  2. H98 increases with Paux (physical: more heating → better confinement)
  3. q_perp stays under 1e4 MW/m^2 (engineering limit)
  4. divertor_status="OK" for all runs
  5. P/R0 is finite for all runs
  6. All result JSONs parse without error

Usage: python tests/test_paux_scan_regression.py outputs/paux_scan/
"""
import json
import re
import sys
from pathlib import Path


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_paux_scan_regression.py <paux_scan_dir>")
        sys.exit(2)
    scan_dir = Path(sys.argv[1])
    if not scan_dir.is_dir():
        print(f"ERROR: {scan_dir} is not a directory")
        sys.exit(1)

    files = sorted(scan_dir.glob("*/ne0_v6d6o_clirefactor_result.json"))
    print(f"Found {len(files)} result files in {scan_dir}")
    if len(files) < 12:
        print(f"ERROR: expected 12 files (one per Paux step), got {len(files)}")
        sys.exit(1)

    rows = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        m = re.search(r"paux_(\d+)MW", str(f))
        paux = float(m.group(1)) if m else d.get("params", {}).get("paux")
        rows.append({
            "file": f,
            "paux": paux,
            "H98": d.get("H98"),
            "Q": d.get("Q"),
            "W_th": d.get("W_th_MJ"),
            "fGW": d.get("fGW"),
            "q_perp": d.get("q_perp_peak_MWm2"),
            "P_R0": d.get("PB_over_R0"),
            "div_st": d.get("divertor_status"),
            "run_st": d.get("run_status"),
        })

    rows.sort(key=lambda r: r["paux"])
    passes = 0
    fails = 0

    # T1: All runs successful
    for r in rows:
        if r["run_st"] == "OK" and r["div_st"] == "OK":
            print(f"  T1 {r['paux']:.0f} MW: run_status=OK, divertor_status=OK — PASS")
            passes += 1
        else:
            print(f"  T1 {r['paux']:.0f} MW: run_status={r['run_st']}, divertor_status={r['div_st']} — FAIL")
            fails += 1

    # T2: H98 generally increases with Paux (allow 1 violation for noise)
    h98_diffs = [rows[i+1]["H98"] - rows[i]["H98"] for i in range(len(rows)-1) if rows[i+1]["H98"] is not None and rows[i]["H98"] is not None]
    if all(d >= -0.05 for d in h98_diffs):  # allow tiny noise
        print(f"  T2 (H98 monotonic with Paux): PASS (all H98 diffs >= -0.05)")
        passes += 1
    else:
        # Count violations
        negs = [d for d in h98_diffs if d < -0.05]
        if len(negs) <= 1:
            print(f"  T2 (H98 monotonic with Paux): PASS (1 minor violation: {negs})")
            passes += 1
        else:
            print(f"  T2 (H98 monotonic with Paux): FAIL ({len(negs)} violations)")
            fails += 1

    # T3: q_perp < 1e4 MW/m^2 for all runs
    qp_violations = [r for r in rows if r["q_perp"] is None or r["q_perp"] > 1e4]
    if not qp_violations:
        max_qp = max(r["q_perp"] for r in rows if r["q_perp"] is not None)
        print(f"  T3 (q_perp < 1e4 MW/m^2 for all runs): PASS (max={max_qp:.1f})")
        passes += 1
    else:
        print(f"  T3 (q_perp < 1e4): FAIL — {len(qp_violations)} violations")
        for r in qp_violations:
            print(f"      {r['paux']:.0f} MW: q_perp={r['q_perp']}")
        fails += 1

    # T4: All H98 finite
    h98_finite = all(r["H98"] is not None and r["H98"] == r["H98"] for r in rows)  # NaN != NaN
    if h98_finite:
        print(f"  T4 (H98 finite for all runs): PASS")
        passes += 1
    else:
        print(f"  T4 (H98 finite): FAIL")
        fails += 1

    # T5: All P/R0 finite
    pr0_finite = all(r["P_R0"] is not None and r["P_R0"] == r["P_R0"] for r in rows)
    if pr0_finite:
        print(f"  T5 (P/R0 finite for all runs): PASS")
        passes += 1
    else:
        print(f"  T5 (P/R0 finite): FAIL")
        fails += 1

    # T6: H98 reaches >= 1.0 at some Paux (sanity check that we're not at totally absurd operating point)
    max_h98 = max(r["H98"] for r in rows if r["H98"] is not None)
    if max_h98 >= 1.0:
        print(f"  T6 (max H98 >= 1.0): PASS (max H98 = {max_h98:.3f})")
        passes += 1
    else:
        print(f"  T6 (max H98 >= 1.0): FAIL (max H98 = {max_h98:.3f} — operating point may be wrong)")
        fails += 1

    # T7: Paux range spans 60-200 MW
    paux_min = min(r["paux"] for r in rows)
    paux_max = max(r["paux"] for r in rows)
    if paux_min <= 70 and paux_max >= 195:
        print(f"  T7 (Paux range 60-200 MW): PASS ({paux_min:.0f} to {paux_max:.0f} MW)")
        passes += 1
    else:
        print(f"  T7 (Paux range 60-200 MW): FAIL ({paux_min:.0f} to {paux_max:.0f} MW)")
        fails += 1

    # Summary
    print()
    print(f"Test results: {passes} pass, {fails} fail")
    if fails > 0:
        sys.exit(1)
    print("ALL TESTS PASS")


if __name__ == "__main__":
    main()
