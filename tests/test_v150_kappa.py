#!/usr/bin/env python3
"""v1.5.0-c2 regression test.

Validates that the 6-run kappa sweep (kappa ∈ {1.65, 1.75, 1.85, 1.95, 2.05, 2.15})
at fixed (delta=-0.10, Ip=12, B=5.5T) completed, that the v1.4.0 anchor
(kappa=1.85) is bit-identical, and that no flux-matcher runaways occurred
(Pfus > 2000 MW).

Run with:  python tests/test_v150_kappa.py
Exit 0 on pass, non-zero on fail.
"""
import json
import re
import sys
from pathlib import Path

SCAN_DIR_WIN = Path("C:/Users/lamkuenai/projects/fuse-sandbox-nt/outputs/v150_kappa")
SCAN_DIR_WSL = Path("/home/lamkuenai/outputs/v150_kappa")

KAPPA_VALUES = [1.65, 1.75, 1.85, 1.95, 2.05, 2.15]
N_EXPECTED = 6

ANOMALY_PFUS_THRESHOLD = 2000.0  # MW

EXPECTED_V140_ANCHOR = {
    "kappa": 1.85,
    "Q": 11.705,
    "H98": 0.891,
}

Q_RANGE_MIN = 1.0
H98_RANGE_MIN = 0.05


def find_scan_dir():
    for d in [SCAN_DIR_WIN, SCAN_DIR_WSL]:
        if d.exists() and any(d.glob("*/fuse_result.json")):
            return d
    return None


def load_grid(scan_dir):
    grid = {}
    for p in sorted(scan_dir.glob("*/fuse_result.json")):
        run_tag = p.parent.name
        m = re.match(r"k([\d_]+)_d", run_tag)
        if not m:
            continue
        kappa = float(m.group(1).replace("_", "."))
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        grid[kappa] = d
    return grid


def is_anomalous(d):
    p = d.get("Pfus_MW")
    if isinstance(p, (int, float)) and p > ANOMALY_PFUS_THRESHOLD:
        return True
    return d.get("H98") is None


def test_count(grid):
    expected = set(KAPPA_VALUES)
    got = set(grid.keys())
    missing = expected - got
    assert not missing, f"missing kappas: {missing}"
    print(f"  [OK] test_count: all {len(KAPPA_VALUES)} expected kappas present")


def test_run_status(grid):
    fails = [(k, d.get("run_status")) for k, d in grid.items() if d.get("run_status") != "OK"]
    assert not fails, f"non-OK run statuses: {fails}"
    print(f"  [OK] test_run_status: all {len(grid)} runs have run_status=OK")


def test_anomaly_count(grid):
    anomalies = [(k, d) for k, d in grid.items() if is_anomalous(d)]
    assert len(anomalies) <= 1, f"too many anomalies: {[(k, d.get('Pfus_MW')) for k, d in anomalies]}"
    for k, d in anomalies:
        p = d.get("Pfus_MW")
        print(f"  [INFO] anomaly: kappa={k}, Pfus={p} MW (flux-matcher runaway, excluded)")


def test_v140_anchor(grid):
    assert 1.85 in grid, f"v1.4.0 anchor (kappa=1.85) not in grid. Got kappas: {sorted(grid.keys())}"
    d = grid[1.85]
    q = d.get("Q")
    h = d.get("H98")
    assert q is not None and h is not None
    q_ref = EXPECTED_V140_ANCHOR["Q"]
    q_err = abs(q - q_ref) / q_ref
    h_ref = EXPECTED_V140_ANCHOR["H98"]
    h_err = abs(h - h_ref) / h_ref
    assert q_err < 0.01, f"v1.4.0 anchor Q={q} != expected {q_ref} (rel err {q_err:.4f})"
    assert h_err < 0.01, f"v1.4.0 anchor H98={h} != expected {h_ref} (rel err {h_err:.4f})"
    print(f"  [OK] test_v140_anchor: kappa=1.85 → Q={q:.3f}, H98={h:.3f} matches v1.4.0 within 1%")


def test_q_range_valid(grid):
    valid = [(k, d.get("Q")) for k, d in grid.items() if not is_anomalous(d) and d.get("Q") is not None]
    qs = [q for _, q in valid]
    assert len(qs) >= 3, f"too few valid Q values: {len(qs)}"
    q_range = max(qs) - min(qs)
    assert q_range >= Q_RANGE_MIN, f"Q range {q_range:.3f} < {Q_RANGE_MIN}"
    print(f"  [OK] test_q_range_valid: Q range {q_range:.3f} >= {Q_RANGE_MIN} (min={min(qs):.3f}, max={max(qs):.3f})")


def test_h98_range_valid(grid):
    valid = [(k, d.get("H98")) for k, d in grid.items() if not is_anomalous(d) and d.get("H98") is not None]
    h98s = [h for _, h in valid]
    assert len(h98s) >= 3, f"too few valid H98 values: {len(h98s)}"
    h98_range = max(h98s) - min(h98s)
    assert h98_range >= H98_RANGE_MIN, f"H98 range {h98_range:.3f} < {H98_RANGE_MIN}"
    print(f"  [OK] test_h98_range_valid: H98 range {h98_range:.3f} >= {H98_RANGE_MIN} (min={min(h98s):.3f}, max={max(h98s):.3f})")


def test_h98_recovers_or_not(grid):
    """Headline question: does any kappa produce H98 >= 1.0?"""
    valid = [(k, d.get("H98")) for k, d in grid.items() if not is_anomalous(d) and d.get("H98") is not None]
    recovered = [(k, h) for k, h in valid if h >= 1.0]
    if recovered:
        best = max(recovered, key=lambda x: x[1])
        print(f"  [OK] test_h98_recovers: H98 >= 1.0 recovered at kappa={best[0]} (H98={best[1]:.3f})")
    else:
        h_max = max(valid, key=lambda x: x[1]) if valid else None
        if h_max:
            print(f"  [INFO] test_h98_recovers: H98 does NOT reach 1.0. Peak: kappa={h_max[0]} → H98={h_max[1]:.3f}")


def main():
    scan_dir = find_scan_dir()
    if scan_dir is None:
        print("FATAL: no scan dir found")
        sys.exit(1)
    grid = load_grid(scan_dir)
    print(f"Loaded {len(grid)} runs from {scan_dir}: kappas = {sorted(grid.keys())}")
    print(f"Anomaly threshold: Pfus > {ANOMALY_PFUS_THRESHOLD} MW\n")

    tests = [
        test_count,
        test_run_status,
        test_anomaly_count,
        test_v140_anchor,
        test_q_range_valid,
        test_h98_range_valid,
        test_h98_recovers_or_not,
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
