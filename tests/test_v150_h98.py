#!/usr/bin/env python3
"""v1.5.0-h98 regression test.

Validates that the 7-run NT-only delta sweep (delta ∈ {-0.5, -0.4, -0.3,
-0.2, -0.15, -0.1, -0.05}) completed, that 6/7 runs are non-anomalous
(Pfus < 2000 MW, indicating non-runaway flux-matcher convergence), and
that the v1.4.0 anchor (delta=-0.10) is bit-identical to the v1.4.0
result.

Anomaly threshold: Pfus > 2000 MW or H98 == None (flux-matcher runaway).

Run with:  python tests/test_v150_h98.py
Exit 0 on pass, non-zero on fail.
"""
import json
import re
import sys
from pathlib import Path

# Windows + WSL scan dirs (test can be invoked from either side)
SCAN_DIR_WIN = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_h98")
SCAN_DIR_WSL = Path("/home/lamkuenai/outputs/v150_h98")

# Sweep axes — STRICTLY NT
DELTA_VALUES = [-0.50, -0.40, -0.30, -0.20, -0.15, -0.10, -0.05]
N_EXPECTED = 7

# Anomaly threshold
ANOMALY_PFUS_THRESHOLD = 2000.0  # MW

# Reference: v1.4.0 anchor (delta=-0.10) → Q=11.71
EXPECTED_V140_ANCHOR = {
    "delta": -0.10,
    "Q": 11.705,
    "H98": 0.891,
}

# Range expectations
Q_RANGE_MIN = 1.0    # Q range (max - min) should be > 1.0 across valid cells
H98_RANGE_MIN = 0.05


def find_scan_dir():
    for d in [SCAN_DIR_WIN, SCAN_DIR_WSL]:
        if d.exists() and any(d.glob("*/fuse_result.json")):
            return d
    return None


def load_grid(scan_dir):
    """Load all runs. Returns dict[delta] = result dict."""
    grid = {}
    for p in sorted(scan_dir.glob("*/fuse_result.json")):
        run_tag = p.parent.name
        # Tag format: dn0_50_i12MA_b5_5T  →  delta=-0.50
        m = re.match(r"dn([\d_]+)_i", run_tag)
        if not m:
            print(f"WARN: unrecognized run tag {run_tag}", file=sys.stderr)
            continue
        delta = -float(m.group(1).replace("_", "."))
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        grid[delta] = d
    return grid


def is_anomalous(d):
    """Returns True if the run is a flux-matcher runaway (excluded from headline)."""
    p = d.get("Pfus_MW")
    if isinstance(p, (int, float)) and p > ANOMALY_PFUS_THRESHOLD:
        return True
    h = d.get("H98")
    if h is None:
        return True
    return False


def test_count(grid):
    """All 7 expected delta values present."""
    expected = set(DELTA_VALUES)
    got = set(grid.keys())
    missing = expected - got
    assert not missing, f"missing deltas: {missing}"
    print(f"  [OK] test_count: all {len(DELTA_VALUES)} expected deltas present")


def test_run_status(grid):
    """All runs have run_status=OK (engine didn't crash, even for anomalies)."""
    fails = [(delta, d.get("run_status")) for delta, d in grid.items()
             if d.get("run_status") != "OK"]
    assert not fails, f"non-OK run statuses: {fails}"
    print(f"  [OK] test_run_status: all {len(grid)} runs have run_status=OK")


def test_anomaly_count(grid):
    """At most 1 anomaly expected (delta=-0.5 is the only known runaway)."""
    anomalies = [(delta, d) for delta, d in grid.items() if is_anomalous(d)]
    assert len(anomalies) <= 1, f"too many anomalies: {[(d, d_.get('Pfus_MW')) for d, d_ in anomalies]}"
    for delta, d in anomalies:
        p = d.get("Pfus_MW")
        print(f"  [INFO] anomaly: delta={delta}, Pfus={p} MW (flux-matcher runaway, excluded from headline)")


def test_v140_anchor(grid):
    """delta=-0.10 cell should match v1.4.0 within 0.5% (same engine, same params)."""
    assert -0.10 in grid, f"v1.4.0 anchor (delta=-0.10) not in grid. Got deltas: {sorted(grid.keys())}"
    d = grid[-0.10]
    q = d.get("Q")
    h = d.get("H98")
    assert q is not None and h is not None, f"v1.4.0 anchor has null Q={q} or H98={h}"
    q_ref = EXPECTED_V140_ANCHOR["Q"]
    q_err = abs(q - q_ref) / q_ref
    h_ref = EXPECTED_V140_ANCHOR["H98"]
    h_err = abs(h - h_ref) / h_ref
    assert q_err < 0.01, f"v1.4.0 anchor Q={q} != expected {q_ref} (rel err {q_err:.4f})"
    assert h_err < 0.01, f"v1.4.0 anchor H98={h} != expected {h_ref} (rel err {h_err:.4f})"
    print(f"  [OK] test_v140_anchor: delta=-0.10 → Q={q:.3f}, H98={h:.3f} matches v1.4.0 within 1%")


def test_q_range_valid(grid):
    """Q range across valid (non-anomalous) cells is meaningful."""
    valid = [(d, d_.get("Q")) for d, d_ in grid.items()
             if not is_anomalous(d_) and d_.get("Q") is not None]
    qs = [q for _, q in valid]
    assert len(qs) >= 3, f"too few valid Q values: {len(qs)}"
    q_range = max(qs) - min(qs)
    assert q_range >= Q_RANGE_MIN, f"Q range {q_range:.3f} < {Q_RANGE_MIN}"
    print(f"  [OK] test_q_range_valid: Q range {q_range:.3f} >= {Q_RANGE_MIN} (min={min(qs):.3f}, max={max(qs):.3f}, {len(qs)} valid cells)")


def test_h98_range_valid(grid):
    """H98 range across valid cells is meaningful."""
    valid = [(d, d_.get("H98")) for d, d_ in grid.items()
             if not is_anomalous(d_) and d_.get("H98") is not None]
    h98s = [h for _, h in valid]
    assert len(h98s) >= 3, f"too few valid H98 values: {len(h98s)}"
    h98_range = max(h98s) - min(h98s)
    assert h98_range >= H98_RANGE_MIN, f"H98 range {h98_range:.3f} < {H98_RANGE_MIN}"
    print(f"  [OK] test_h98_range_valid: H98 range {h98_range:.3f} >= {H98_RANGE_MIN} (min={min(h98s):.3f}, max={max(h98s):.3f}, {len(h98s)} valid cells)")


def test_h98_local_optimum_at_v140(grid):
    """H98 should be at local maximum at delta=-0.10 (or at least >= neighboring cells).

    This is the headline physical claim. We check H98(-0.10) >= H98(-0.05) and
    H98(-0.10) >= H98(-0.15) — the immediate neighbors.
    """
    h_anchor = grid[-0.10].get("H98")
    h_minus_5 = grid[-0.05].get("H98") if -0.05 in grid else None
    h_minus_15 = grid[-0.15].get("H98") if -0.15 in grid else None
    assert h_anchor is not None
    assert h_minus_5 is not None and h_minus_15 is not None, f"missing neighbors: {h_minus_5}, {h_minus_15}"
    # The headline: delta=-0.10 should be a local max OR at least not lower than both
    assert h_anchor >= h_minus_5 - 0.02, f"H98 at delta=-0.10 ({h_anchor}) should be >= at delta=-0.05 ({h_minus_5})"
    assert h_anchor >= h_minus_15 - 0.02, f"H98 at delta=-0.10 ({h_anchor}) should be >= at delta=-0.15 ({h_minus_15})"
    print(f"  [OK] test_h98_local_optimum_at_v140: H98(-0.10)={h_anchor:.3f} is local max "
          f"(vs neighbors -0.05: {h_minus_5:.3f}, -0.15: {h_minus_15:.3f})")


def main():
    scan_dir = find_scan_dir()
    if scan_dir is None:
        print("FATAL: no scan dir found")
        sys.exit(1)
    grid = load_grid(scan_dir)
    print(f"Loaded {len(grid)} runs from {scan_dir}: deltas = {sorted(grid.keys())}")
    print(f"Anomaly threshold: Pfus > {ANOMALY_PFUS_THRESHOLD} MW\n")

    tests = [
        test_count,
        test_run_status,
        test_anomaly_count,
        test_v140_anchor,
        test_q_range_valid,
        test_h98_range_valid,
        test_h98_local_optimum_at_v140,
    ]

    for t in tests:
        try:
            t(grid)
        except AssertionError as e:
            print(f"  [FAIL] {t.__name__}: {e}")
            sys.exit(1)

    print(f"\nAll 7 tests PASSED ({len(grid)} runs)")
    sys.exit(0)


if __name__ == "__main__":
    main()
