#!/usr/bin/env python3
"""Regression test: PT-GUARD behavior on NT vs PT.

Usage:
  python3 test_pt_guard.py <path-to-NT-json> <path-to-PT-json>

Asserts:
  - NT json: pt_guard_triggered=false, q_perp_peak finite and < 1e3 MW/m²,
    divertor_status='OK'
  - PT json: pt_guard_triggered=true, q_perp_peak=NaN, q_par_peak=NaN,
    power_incident_MW=NaN, wetted_area_m2=NaN, lambda_q_mm=NaN,
    P_sol_to_target_MW=NaN, divertor_status='boundary_unavailable',
    divertor_error_short is non-empty

Exit code 0 = all pass; 1 = at least one failure.
"""
import json
import math
import sys

def is_nan(x):
    if x is None: return True
    if isinstance(x, str): return False
    if isinstance(x, float) and math.isnan(x): return True
    return False

def is_finite(x):
    if x is None: return False
    if isinstance(x, str): return False
    if isinstance(x, float) and (math.isnan(x) or math.isinf(x)): return False
    return True

def check(label, condition, details=""):
    status = "PASS" if condition else "FAIL"
    line = f"  [{status}] {label}"
    if details and not condition:
        line += f"  ({details})"
    print(line)
    return condition

def test_nt(path):
    print(f"\n=== NT smoke test: {path} ===")
    with open(path) as f:
        d = json.load(f)
    all_ok = True
    all_ok &= check("pt_guard_triggered == false", d.get("pt_guard_triggered") == False,
                    f"got {d.get('pt_guard_triggered')!r}")
    qpp = d.get("q_perp_peak_MWm2")
    all_ok &= check("q_perp_peak_MWm2 is finite", is_finite(qpp), f"got {qpp!r}")
    all_ok &= check("q_perp_peak_MWm2 < 1e3 MW/m²", is_finite(qpp) and qpp < 1e3,
                    f"got {qpp!r}")
    all_ok &= check("divertor_status == 'OK'", d.get("divertor_status") == "OK",
                    f"got {d.get('divertor_status')!r}")
    return all_ok

def test_pt(path):
    print(f"\n=== PT smoke test: {path} ===")
    with open(path) as f:
        d = json.load(f)
    all_ok = True
    all_ok &= check("pt_guard_triggered == true", d.get("pt_guard_triggered") == True,
                    f"got {d.get('pt_guard_triggered')!r}")
    for field in ("q_perp_peak_MWm2", "q_par_peak_MWm2", "power_incident_MW",
                  "wetted_area_m2", "lambda_q_mm", "P_sol_to_target_MW"):
        all_ok &= check(f"{field} == NaN", is_nan(d.get(field)),
                        f"got {d.get(field)!r}")
    all_ok &= check("divertor_status == 'boundary_unavailable'",
                    d.get("divertor_status") == "boundary_unavailable",
                    f"got {d.get('divertor_status')!r}")
    err = d.get("divertor_error_short", "")
    all_ok &= check("divertor_error_short is non-empty", isinstance(err, str) and len(err) > 0,
                    f"got {err!r}")
    return all_ok

def main():
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <NT-json> <PT-json>", file=sys.stderr)
        sys.exit(2)
    nt_path, pt_path = sys.argv[1], sys.argv[2]
    ok_nt = test_nt(nt_path)
    ok_pt = test_pt(pt_path)
    print()
    if ok_nt and ok_pt:
        print("All checks passed.")
        sys.exit(0)
    else:
        print("FAIL: at least one check failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
