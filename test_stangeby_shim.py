#!/usr/bin/env python3
"""Regression test: Stangeby shim fields present and correct.

Usage:
  python3 test_stangeby_shim.py <lengyel-json> <stangeby-unseeded-json> <stangeby-seeded-json>

Asserts:
  - All jsons have: divertor_actor_impurities, divertor_actor_impurities_fraction,
    stangeby_impurity_response_status
  - All jsons have: units_note (a Dict) with q_rad_MWm2, q_parallel_omp_MWm2 entries
  - Lengyel json: stangeby_impurity_response_status == "n/a"
  - Stangeby unseeded json: stangeby_impurity_response_status == "no_impurities_requested",
    divertor_actor_impurities == []
  - Stangeby seeded json (Ne 2%): stangeby_impurity_response_status ==
    "impurities_passed_but_model_ignores_them_in_wMW3T",
    divertor_actor_impurities contains :ne,
    divertor_actor_impurities_fraction contains 0.02

Exit code 0 = all pass; 1 = at least one failure.
"""
import json
import sys

def check(label, condition, details=""):
    status = "PASS" if condition else "FAIL"
    line = f"  [{status}] {label}"
    if details and not condition:
        line += f"  ({details})"
    print(line)
    return condition

SHIM_FIELDS = ("divertor_actor_impurities", "divertor_actor_impurities_fraction",
               "stangeby_impurity_response_status")
UNITS_FIELDS = ("q_rad_MWm2", "q_parallel_omp_MWm2")

def test_shim_present(path, label):
    print(f"\n=== {label}: {path} ===")
    with open(path) as f:
        d = json.load(f)
    all_ok = True
    for f in SHIM_FIELDS:
        all_ok &= check(f"has {f}", f in d, f"missing")
    units = d.get("units_note", {})
    all_ok &= check("units_note is a dict", isinstance(units, dict), f"got {type(units).__name__}")
    for f in UNITS_FIELDS:
        all_ok &= check(f"units_note has {f}", f in units, f"missing")
    return all_ok, d

def test_lengyel(d):
    all_ok = True
    all_ok &= check("stangeby_impurity_response_status == 'n/a'",
                    d.get("stangeby_impurity_response_status") == "n/a",
                    f"got {d.get('stangeby_impurity_response_status')!r}")
    return all_ok

def test_stangeby_unseeded(d):
    all_ok = True
    all_ok &= check("stangeby_impurity_response_status == 'no_impurities_requested'",
                    d.get("stangeby_impurity_response_status") == "no_impurities_requested",
                    f"got {d.get('stangeby_impurity_response_status')!r}")
    all_ok &= check("divertor_actor_impurities == []",
                    d.get("divertor_actor_impurities") == [],
                    f"got {d.get('divertor_actor_impurities')!r}")
    return all_ok

def test_stangeby_ne2p(d):
    all_ok = True
    all_ok &= check("stangeby_impurity_response_status == 'impurities_passed_but_model_ignores_them_in_wMW3T'",
                    d.get("stangeby_impurity_response_status") == "impurities_passed_but_model_ignores_them_in_wMW3T",
                    f"got {d.get('stangeby_impurity_response_status')!r}")
    imp = d.get("divertor_actor_impurities", [])
    all_ok &= check("divertor_actor_impurities contains :ne",
                    ":ne" in imp or "ne" in imp, f"got {imp!r}")
    fracs = d.get("divertor_actor_impurities_fraction", [])
    all_ok &= check("divertor_actor_impurities_fraction contains 0.02",
                    0.02 in fracs, f"got {fracs!r}")
    return all_ok

def main():
    if len(sys.argv) != 4:
        print(f"Usage: {sys.argv[0]} <lengyel-json> <stangeby-unseeded-json> <stangeby-ne2p-json>", file=sys.stderr)
        sys.exit(2)
    lengyel_p, sun_p, sne2p_p = sys.argv[1], sys.argv[2], sys.argv[3]
    ok1, d_lengyel = test_shim_present(lengyel_p, "Lengyel unseeded")
    ok2, d_sun    = test_shim_present(sun_p,    "Stangeby unseeded")
    ok3, d_sne2p  = test_shim_present(sne2p_p,  "Stangeby Ne 2%")
    ok4 = test_lengyel(d_lengyel)
    ok5 = test_stangeby_unseeded(d_sun)
    ok6 = test_stangeby_ne2p(d_sne2p)
    print()
    if all([ok1, ok2, ok3, ok4, ok5, ok6]):
        print("All checks passed.")
        sys.exit(0)
    else:
        print("FAIL: at least one check failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()
