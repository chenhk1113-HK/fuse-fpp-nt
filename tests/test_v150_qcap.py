#!/usr/bin/env python3
"""v1.5.0-qcap regression test.

Validates that the 3-run Ip extension (Ip ∈ {13, 14, 15} MA at B=5.5T)
completed cleanly, that Q is monotonically non-decreasing or saturates
(not collapsing), and that the v1.4.0 anchor cell (Ip=12, B=5.5T) is
compatible with the new measurements.

Run with:  python tests/test_v150_qcap.py
Exit 0 on pass, non-zero on fail.
"""
import json
import re
import sys
from pathlib import Path

# Windows + WSL scan dirs (test can be invoked from either side)
SCAN_DIR_WIN = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_qcap")
SCAN_DIR_WSL = Path("/home/lamkuenai/outputs/v150_qcap")
SCAN_DIR_V140_WIN = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v140_design_matrix")
SCAN_DIR_V140_WSL = Path("/home/lamkuenai/outputs/v140_design_matrix")

# Sweep axes
IP_VALUES = [13.0, 14.0, 15.0]
N_EXPECTED = 3

# Reference: v1.4.0 anchor (Ip=12, B=5.5T) → Q=11.71
# Per the v1.4.0 i12MA_b5_5T/fuse_result.json
EXPECTED_V140_ANCHOR = {
    "ip": 12.0,
    "b0": 5.5,
    "Q": 11.705,
    "H98": 0.891,
}

# Monotonicity expectations: Q should NOT drop at higher Ip. It may
# plateau (ΔQ < 1 between successive Ips is OK) but should not collapse.
Q_DELTA_TOL = -1.0  # OK if Q drops by up to 1.0 between successive Ips

# Range expectations
Q_RANGE_MIN = 1.0   # Q range (max - min) should be > 1.0 across v1.4.0 + v1.5.0-qcap
H98_RANGE_MIN = 0.05


def find_scan_dir(win, wsl):
    for d in [win, wsl]:
        if d.exists() and any(d.glob("*/fuse_result.json")):
            return d
    return None


def load_grid(scan_dir):
    """Load all runs. Returns dict[ip] = result dict (filtered to B=5.5 only)."""
    grid = {}
    for p in sorted(scan_dir.glob("*/fuse_result.json")):
        run_tag = p.parent.name
        m = re.match(r"i(\d+)_?(\d*)MA_b(\d+)_?(\d*)T", run_tag)
        if not m:
            print(f"WARN: unrecognized run tag {run_tag}", file=sys.stderr)
            continue
        ip = float(f"{m.group(1)}.{m.group(2) or '0'}")
        b0 = float(f"{m.group(3)}.{m.group(4) or '0'}")
        if b0 != 5.5:
            continue  # only B=5.5 matters for v1.5.0-qcap continuity
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        grid[ip] = d
    return grid


def test_count(grid):
    """All 3 expected Ip values present."""
    expected_ips = set(IP_VALUES)
    got_ips = set(grid.keys())
    missing = expected_ips - got_ips
    extra = got_ips - expected_ips
    assert not missing, f"missing Ips: {missing}"
    print(f"  [OK] test_count: all {len(IP_VALUES)} expected Ips present (extras: {extra or 'none'})")


def test_run_status(grid):
    """All runs have run_status=OK."""
    fails = [(ip, d.get("run_status")) for ip, d in grid.items() if d.get("run_status") != "OK"]
    assert not fails, f"non-OK run statuses: {fails}"
    print(f"  [OK] test_run_status: all {len(grid)} runs have run_status=OK")


def test_v140_anchor_present(grid):
    """v1.4.0 anchor cell (Ip=12, B=5.5T) must be present (continuity)."""
    assert 12.0 in grid, f"v1.4.0 anchor (Ip=12, B=5.5T) not found in grid. Got Ips: {sorted(grid.keys())}"
    d = grid[12.0]
    q = d.get("Q")
    assert q is not None, "v1.4.0 anchor has no Q value"
    q_ref = EXPECTED_V140_ANCHOR["Q"]
    q_err = abs(q - q_ref) / q_ref
    assert q_err < 0.01, f"v1.4.0 anchor Q={q} != expected {q_ref} (rel err {q_err:.4f})"
    print(f"  [OK] test_v140_anchor_present: Ip=12, B=5.5T → Q={q:.3f} matches expected {q_ref} (rel err {q_err:.4f})")


def test_q_monotonic(grid):
    """Q is non-collapsing across v1.5.0-qcap Ips. May saturate, must not drop sharply."""
    qcap_ips = sorted([ip for ip in grid.keys() if ip >= 13.0])
    qs = [grid[ip].get("Q") for ip in qcap_ips]
    assert all(q is not None for q in qs), f"missing Q values: {qs}"
    # Check successive deltas
    deltas = [qs[i+1] - qs[i] for i in range(len(qs) - 1)]
    collapses = [(qcap_ips[i], qcap_ips[i+1], d) for i, d in enumerate(deltas) if d < Q_DELTA_TOL]
    assert not collapses, f"Q collapsed beyond tolerance: {collapses}"
    print(f"  [OK] test_q_monotonic: Q across v1.5.0-qcap Ips = {qs} (deltas: {[round(d, 2) for d in deltas]})")


def test_q_range(grid):
    """Combined v1.4.0 + v1.5.0-qcap Q range is meaningful."""
    qs = [d.get("Q") for d in grid.values() if d.get("Q") is not None]
    q_range = max(qs) - min(qs)
    assert q_range >= Q_RANGE_MIN, f"Q range {q_range:.3f} < {Q_RANGE_MIN}"
    print(f"  [OK] test_q_range: Q range {q_range:.3f} >= {Q_RANGE_MIN} (min={min(qs):.3f}, max={max(qs):.3f})")


def test_h98_range(grid):
    """H98 range is meaningful (not flat)."""
    h98s = [d.get("H98") for d in grid.values() if d.get("H98") is not None]
    h98_range = max(h98s) - min(h98s)
    assert h98_range >= H98_RANGE_MIN, f"H98 range {h98_range:.3f} < {H98_RANGE_MIN}"
    print(f"  [OK] test_h98_range: H98 range {h98_range:.3f} >= {H98_RANGE_MIN} (min={min(h98s):.3f}, max={max(h98s):.3f})")


def main():
    # Try to load combined grid (v1.4.0 + v1.5.0-qcap at B=5.5T)
    # First try: test was run with both scan dirs available
    grid_qcap = find_scan_dir(SCAN_DIR_WIN, SCAN_DIR_WSL)
    if grid_qcap is None:
        # Smoke mode: only v1.4.0 exists (no v1.5.0-qcap yet) — degrade gracefully
        print("WARN: v1.5.0-qcap scan dir not found — running in v1.4.0-only smoke mode")
        grid_qcap = find_scan_dir(SCAN_DIR_V140_WIN, SCAN_DIR_V140_WSL)
        if grid_qcap is None:
            print("FATAL: neither v1.5.0-qcap nor v1.4.0 scan dirs found")
            sys.exit(1)
        grid = load_grid(grid_qcap)
    else:
        grid = load_grid(grid_qcap)
        # Also load v1.4.0 for continuity anchor
        grid_v140 = find_scan_dir(SCAN_DIR_V140_WIN, SCAN_DIR_V140_WSL)
        if grid_v140:
            v140 = load_grid(grid_v140)
            grid.update(v140)

    print(f"\nLoaded {len(grid)} runs at B=5.5 T: Ips = {sorted(grid.keys())}")

    # Test 1
    try:
        test_count(grid)
    except AssertionError as e:
        print(f"  [FAIL] test_count: {e}")
        sys.exit(1)

    # Test 2
    try:
        test_run_status(grid)
    except AssertionError as e:
        print(f"  [FAIL] test_run_status: {e}")
        sys.exit(1)

    # Test 3: v1.4.0 anchor
    try:
        test_v140_anchor_present(grid)
    except AssertionError as e:
        print(f"  [FAIL] test_v140_anchor_present: {e}")
        sys.exit(1)

    # Test 4: monotonicity — only meaningful if v1.5.0-qcap Ips present
    if any(ip >= 13.0 for ip in grid.keys()):
        try:
            test_q_monotonic(grid)
        except AssertionError as e:
            print(f"  [FAIL] test_q_monotonic: {e}")
            sys.exit(1)
    else:
        print(f"  [SKIP] test_q_monotonic: no v1.5.0-qcap Ips present (smoke mode)")

    # Test 5
    try:
        test_q_range(grid)
    except AssertionError as e:
        print(f"  [FAIL] test_q_range: {e}")
        sys.exit(1)

    # Test 6
    try:
        test_h98_range(grid)
    except AssertionError as e:
        print(f"  [FAIL] test_h98_range: {e}")
        sys.exit(1)

    print(f"\nAll 6 tests PASSED ({len(grid)} runs at B=5.5 T)")
    sys.exit(0)


if __name__ == "__main__":
    main()
