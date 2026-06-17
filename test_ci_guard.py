#!/usr/bin/env python3
"""FUSE v6d.6a CI guard test (review-6).

Fails CI if q_perp_peak_MWm2 > 1e4 AND pt_guard_triggered == False.
This is the regression test the review asked for: "Add a deterministic CI
test: if q_perp_peak_MWm2 > 1e4 and pt_guard_triggered == false, fail the
CI (detect regressions)."

Usage:
    python3 test_ci_guard.py /path/to/fuse_result.json
    python3 test_ci_guard.py  # uses /tmp/fuse_result.json

Exits 0 on pass, 1 on fail.
"""
import json
import sys
import os

def check(json_path):
    if not os.path.exists(json_path):
        print(f"FAIL: {json_path} not found")
        return 1
    with open(json_path) as f:
        d = json.load(f)

    q_perp = d.get("q_perp_peak_MWm2", None)
    pt_guard = bool(d.get("pt_guard_triggered", False))
    div_status = d.get("divertor_status", "")
    tags = d.get("diagnostic_tags", [])

    print(f"  json:                  {json_path}")
    print(f"  q_perp_peak_MWm2:      {q_perp}")
    print(f"  pt_guard_triggered:    {pt_guard}")
    print(f"  divertor_status:       {div_status}")
    print(f"  diagnostic_tags:       {tags}")

    # Guard 1: unphysical heat flux without guard trigger
    if q_perp is not None and not (isinstance(q_perp, str)) and q_perp > 1e4 and not pt_guard:
        print(f"FAIL: q_perp_peak_MWm2 = {q_perp:.3e} > 1e4 but pt_guard_triggered=False")
        print(f"  This means the engine returned an unphysical heat-flux value WITHOUT")
        print(f"  triggering the PT-GUARD. The guard should have suppressed this run.")
        return 1

    # Guard 2: H98_suspect tag but H98_achieved reported as a finite, non-NaN number
    if "H98_suspect" in tags:
        h98 = d.get("H98_achieved", None)
        if h98 is not None and not (isinstance(h98, str)) and h98 == h98:  # not NaN
            print(f"WARN: H98_suspect tag set but H98_achieved={h98} is finite.")
            print(f"  This is not a hard fail — H98_achieved is the EFL value and is")
            print(f"  intentionally retained — but downstream consumers should gate on")
            print(f"  the H98_suspect tag rather than the H98_achieved value.")

    # Guard 3: optionB_r_outboard_used without pt_guard_triggered (suspicious)
    if "optionB_r_outboard_used" in tags and not pt_guard and "pt_guard_triggered" not in tags:
        print(f"INFO: optionB_r_outboard_used=True, pt_guard_triggered=False.")
        print(f"  Acceptable for delta=+0.3 runs where R_omp populated cleanly.")
        print(f"  Not a hard fail.")

    # Guard 4: stangeby_shim_active but q_rad varying (would contradict upstream bug)
    # We can't fully check this without comparing across cases; just log it.
    if "stangeby_shim_active" in tags:
        print(f"INFO: stangeby_shim_active tag set. Stangeby results are expected to be")
        print(f"  bit-identical across impurity fractions. Do not use for cross-validation.")

    print(f"PASS: {json_path} passes all v6d.6a CI guards.")
    return 0


if __name__ == "__main__":
    fp = sys.argv[1] if len(sys.argv) > 1 else "/tmp/fuse_result.json"
    sys.exit(check(fp))
